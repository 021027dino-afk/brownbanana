import sys, os, json, pickle, math, numpy as np, cv2
sys.path.insert(0,'/tmp/scripts')
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from arms import arms_final

OUT='/tmp/l2d/out2'; os.makedirs(OUT,exist_ok=True)
# manual glasses geometry (original pixel coords)
GLASSES={
 1:[('ell',443,256,76,40,5),('ell',557,252,86,42,5),('box',477,243,519,258),('box',396,238,409,249),('box',589,228,610,244)],
 5:[('ell',443,315,86,66,5),('ell',564,315,86,65,5),('box',480,295,526,309),('box',384,296,403,307),('box',604,295,623,307),('box',476,308,487,321),('box',517,308,528,321)],
 11:[('rect',430,207,499,233,4),('rect',526,207,595,233,4),('box',497,207,529,220),('box',419,203,435,214),('box',588,203,603,214)],
}

def nearest_fill(img, have, want):
    """fill img at `want` pixels with colour of nearest `have` pixel"""
    if not want.any() or not have.any(): return img
    _,(iy,ix)=ndi.distance_transform_edt(~have,return_indices=True)
    o=img.copy(); o[want]=img[iy[want],ix[want]]; return o

def fill_from(img, own, want, blur=2.5):
    src=ndi.binary_erosion(own,iterations=2)
    if src.sum()<50: src=own
    o=nearest_fill(img,src,want)
    if want.any():
        b=cv2.GaussianBlur(o,(0,0),blur); o[want]=b[want]
    return o

def smooth_fill(img, have, want, blur=7):
    o=nearest_fill(img,have,want)
    if want.any():
        b=cv2.GaussianBlur(o,(0,0),blur); o[want]=b[want]
    return o

def labd(a): return cv2.cvtColor(a,cv2.COLOR_RGB2LAB).astype(np.int16)

def glasses_mask(i,a,info,allowed):
    H,W=a.shape[:2]
    if i not in GLASSES: return None
    lab=labd(a); sk=np.array(info['skin']); dist=np.sqrt(((lab-sk)**2).sum(2))
    shp=np.zeros((H,W),np.uint8); box=np.zeros((H,W),bool)
    for s in GLASSES[i]:
        if s[0]=='ell': cv2.ellipse(shp,(s[1],s[2]),(s[3]//2,s[4]//2),0,0,360,1,s[5])
        elif s[0]=='rect': cv2.rectangle(shp,(s[1],s[2]),(s[3],s[4]),1,s[5])
        else: box[s[2]:s[4],s[1]:s[3]]=True
    reg=(shp>0)|box
    g=reg&(dist>10)&allowed
    g=ndi.binary_dilation(g,iterations=1)&reg&allowed&(dist>6)
    return g

# ---------------- eyes ----------------
def split_eye(a,E,info,hairc=None):
    H,W=a.shape[:2]; lab=labd(a)
    skL=info['skin'][0]
    ys,xs=np.where(E); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); eh=y1-y0+1; ew=x1-x0+1
    Lc=lab[:,:,0]; chroma=np.sqrt((lab[:,:,1]-128.)**2+(lab[:,:,2]-128.)**2)
    dark=E&(Lc<0.42*skL)
    upper=np.zeros_like(E)
    cap=max(3,int(0.24*eh))
    for c in range(x0,x1+1):
        col=np.where(dark[y0:y0+int(0.62*eh),c])[0]
        if len(col)==0: continue
        t=col[0]; r=t
        while r+1<int(0.62*eh) and dark[y0+r+1,c] and r-t<cap: r+=1
        upper[y0+t:y0+r+1,c]=True
    upper=ndi.binary_closing(upper,iterations=1)&E
    sk=np.array(info['skin']); dsk=np.sqrt(((lab-sk)**2).sum(2))
    skch=math.hypot(sk[1]-128,sk[2]-128)
    skinlike=E&(dsk<13)
    E=E&~skinlike
    upper&=E
    white=E&(Lc>0.70*skL)&((chroma<skch*0.55)|(Lc>skL+4))&~upper
    rem=E&~upper&~white
    iris=np.zeros_like(E)
    yy_,xx_=np.mgrid[:H,:W]
    cand=rem&(yy_>y0+0.18*eh)
    if cand.sum()>20:
        wgt=(chroma*cand+1e-3*cand)
        ys_,xs_=np.where(cand); ww_=wgt[ys_,xs_]+5
        rx=0.19*ew; ry=0.40*eh
        thr=np.percentile(chroma[cand],50)
        strong=cand&(chroma>=thr)
        if hairc is not None:
            hd=np.min(np.stack([np.sqrt(((lab-c)**2).sum(2)) for c in hairc]),0)
            st2=strong&(hd>16)
            if st2.sum()>15: strong=st2
        colsc=strong.sum(0).astype(float)
        k=max(3,int(2*rx)); conv=np.convolve(colsc,np.ones(k),'same')
        icx=float(np.argmax(conv))
        win=strong&(np.abs(xx_-icx)<rx)
        icy=float(np.where(win)[0].mean()) if win.any() else (ys_*ww_).sum()/ww_.sum()
        ellm=(((xx_-icx)/rx)**2+((yy_-icy)/ry)**2)<=1
        iris=(cand|white)&ellm&~upper
        iris=ndi.binary_fill_holes(iris|(ellm&E&~upper&~(white&~ndi.binary_dilation(cand,iterations=3))))&ellm&E&~upper
    white&=~iris
    lower=rem&~iris
    # pieces of lower that sit high belong to the upper lash
    labl,nl=ndi.label(lower)
    if nl:
        com=ndi.center_of_mass(lower,labl,range(1,nl+1))
        for k,(cy,cx) in enumerate(com,1):
            if cy<y0+0.45*eh: upper|=labl==k; lower&=labl!=k
    sclera=E&~upper&~lower&~iris
    # --- hidden-area fills ---
    # sclera: whole eye opening (E minus lashes) + 3px under upper lash, flat sclera colour under iris
    core=sclera|iris
    if core.sum()>20:
        hull=cv2.convexHull(np.argwhere(core)[:,::-1].astype(np.int32)); hm=np.zeros((H,W),np.uint8); cv2.fillPoly(hm,[hull],1)
        opening=(hm>0)&~lower&~upper|core
    else: opening=core
    opening|=ndi.binary_dilation(opening,iterations=3)&upper
    if sclera.sum()>10:
        sp=a[sclera].reshape(-1,3); lum=sp.mean(1); scol=np.median(sp[lum>=np.percentile(lum,70)],0)
    else: scol=np.array([250,250,252])
    simg=a.copy(); simg[opening&~sclera]=scol.astype(np.uint8)
    # iris: complete the part hidden under upper lash with an ellipse
    iimg=a.copy(); ifull=iris.copy()
    if iris.sum()>30:
        ifull=iris|(ellm&(opening|ndi.binary_dilation(upper,iterations=1)))
        iimg=nearest_fill(a,iris,ifull&~iris)
    # closed eye: smooth arc (convex downward) spanning the eye width, lash colour, tapered
    cl_img=np.zeros_like(a); cl=np.zeros((H,W),np.uint8)
    if upper.any():
        uy,ux=np.where(upper)
        lx,rx=np.percentile(ux,2),np.percentile(ux,98); wd=rx-lx
        base_y=y0+0.62*eh; sag=0.16*wd
        S=4; pad=20
        im=Image.new('L',(int((wd+2*pad)*S),int((sag+2*pad)*S)),0); d=ImageDraw.Draw(im)
        th=max(2.0,0.07*eh)
        pts=[]
        for t in np.linspace(0,1,40):
            px=(pad+t*wd)*S; py=(pad+sag*4*t*(1-t)*0.9)*S
            pts.append((px,py))
        for k in range(len(pts)-1):
            t=k/(len(pts)-1); wdt=th*S*(0.35+0.65*math.sin(math.pi*min(1,t*1.15)))
            d.line([pts[k],pts[k+1]],fill=255,width=max(1,int(wdt)))
        # small outer-corner lash flick
        side=1 if lx+wd/2>info['box'][0]+info['box'][2]/2 else -1
        ex,ey=(pts[-1] if side==1 else pts[0])
        d.line([(ex,ey),(ex+side*6*S,ey-5*S)],fill=255,width=int(th*S*0.6))
        im=im.resize((int(wd+2*pad),int(sag+2*pad)),Image.LANCZOS); arr=np.array(im)
        ox,oy=int(lx-pad),int(base_y-pad-sag*0.3)
        hh,ww=arr.shape; cl[oy:oy+hh,ox:ox+ww]=arr
        dk=np.median(a[upper].reshape(-1,3),0)
        cl_img[cl>0]=dk.astype(np.uint8)
    return dict(sclera=(simg,opening),iris=(iimg,ifull),lower=(a,lower),upper=(a,upper),closed=(cl_img,cl))

# ---------------- mouth ----------------
def open_mouth(a,M,info):
    H,W=a.shape[:2]
    ys,xs=np.where(M); cx=(xs.min()+xs.max())/2; cy=(ys.min()+ys.max())/2
    mw=max(16,xs.max()-xs.min()+1); mh=int(mw*0.55)
    S=4; cw,ch=int(mw*1.3*S),int(mh*1.6*S)
    base=Image.new('RGBA',(cw,ch),(0,0,0,0)); d=ImageDraw.Draw(base)
    ox,oy=cw/2,ch*0.3
    # mouth shape: flat-ish top, round bottom
    poly=[]
    for t in np.linspace(0,math.pi,40):
        poly.append((ox-mw*S/2*math.cos(t), oy+mh*S*math.sin(t)))
    poly=[(ox-mw*S/2,oy)]+poly+[(ox+mw*S/2,oy)]
    d.polygon(poly,fill=(118,38,52,255))
    mk=Image.new('L',(cw,ch),0); ImageDraw.Draw(mk).polygon(poly,fill=255)
    teeth=Image.new('RGBA',(cw,ch),(0,0,0,0)); ImageDraw.Draw(teeth).rectangle([0,oy,cw,oy+mh*S*0.22],fill=(250,248,246,255))
    tongue=Image.new('RGBA',(cw,ch),(0,0,0,0)); ImageDraw.Draw(tongue).ellipse([ox-mw*S*0.3,oy+mh*S*0.55,ox+mw*S*0.3,oy+mh*S*1.25],fill=(222,110,118,255))
    def clip(l):
        al=np.array(l)[:,:,3]; al=np.minimum(al,np.array(mk)); arr=np.array(l); arr[:,:,3]=al; return Image.fromarray(arr)
    teeth=clip(teeth); tongue=clip(tongue)
    line=Image.new('RGBA',(cw,ch),(0,0,0,0)); dk=tuple(int(v) for v in np.median(a[M].reshape(-1,3),0)*0.7)
    ImageDraw.Draw(line).line(poly+[poly[0]],fill=dk+(255,),width=max(2,int(S*1.6)))
    out={}
    for nm,l in (('입안',base),('혀',tongue),('윗니',teeth),('입_테두리',line)):
        l=l.resize((cw//S,ch//S),Image.LANCZOS); arr=np.array(l)
        img=np.zeros((H,W,3),np.uint8); al=np.zeros((H,W),np.uint8)
        px,py=int(cx-cw/S/2),int(cy-ch/S*0.3)
        hh,ww=arr.shape[:2]
        img[py:py+hh,px:px+ww]=arr[:,:,:3]; al[py:py+hh,px:px+ww]=arr[:,:,3]
        out[nm]=(img,al)
    return out

def build(i):
    a,res,info=pickle.load(open(f'/tmp/l2d/cache/{i:02d}.pkl','rb'))
    H,W=a.shape[:2]; x,y,w,h=info['box']
    A=info['alpha']>127; af=info['alpha']
    Ly={nm:(img.copy(),al>127) for nm,img,al in res}
    # ---- background showing through gaps between hair strands (rembg kept it as foreground) ----
    bgc=np.median(np.concatenate([a[:24,:24].reshape(-1,3),a[:24,-24:].reshape(-1,3)]),0)
    near=(np.abs(a.astype(int)-bgc).max(2)<16)&A
    hairm=Ly['back_hair'][1]|Ly['front_hair'][1]|Ly['face'][1]
    lbg,nbg=ndi.label(near)
    holes=np.zeros_like(A)
    if nbg:
        szg=ndi.sum(near,lbg,range(1,nbg+1))
        for k in np.where(szg>=25)[0]+1:
            comp=lbg==k
            ring=ndi.binary_dilation(comp,iterations=3)&~comp
            # rembg is less sure about real gaps (alpha < ~235); hair highlights / white cloth stay at ~250
            if np.median(af[comp])<235 and (ring&(hairm|~A)).sum()>=0.75*ring.sum(): holes|=comp
    if holes.any():   # grow into the rest of the same gap (thin strands split it into pieces)
        grow=near&(af<245)
        holes=ndi.binary_dilation(holes,iterations=8,mask=grow)|holes
    if holes.any():
        A=A&~holes; af=af.copy(); af[holes]=0; info=dict(info); info['alpha']=af
        Ly={nm:(img,m&~holes) for nm,(img,m) in Ly.items()}
    hairB=Ly['back_hair'][1].copy()
    # true back hair (without the head-fill)
    headfill=hairB&~(A&~Ly['body'][1]&~Ly['face'][1]&~Ly['front_hair'][1]&~np.logical_or.reduce([Ly[k][1] for k in Ly if k.startswith(('eye','brow','mouth'))]+[np.zeros_like(A)]))
    backreal=hairB&~headfill
    body=Ly['body'][1].copy(); face=Ly['face'][1].copy(); front=Ly['front_hair'][1].copy()
    # ---- arms ----
    arms=arms_final(i,a,res,info)
    armL=arms.get('L',np.zeros_like(A)); armR=arms.get('R',np.zeros_like(A))
    # ---- hair lying on clothes -> front side hair ----
    torso=ndi.binary_fill_holes(ndi.binary_closing(body|armL|armR,iterations=10))
    side=backreal&torso&(np.arange(H)[:,None]>info['chin'])
    side=ndi.binary_opening(side,iterations=1)
    backreal&=~side
    # ---- glasses ----
    allowed=face|np.logical_or.reduce([Ly[k][1] for k in Ly if k.startswith(('eye','brow'))])
    G=glasses_mask(i,a,info,allowed)
    # ---- clean-up: merge small stray fragments into the layer that surrounds them ----
    def merge_fragments(masks, maxsz=600, iters=2, drop=80):
        names=list(masks)
        for _ in range(iters):
            for nm in names:
                m=masks[nm]
                lb,n=ndi.label(m)
                if n<=1: continue
                sz=ndi.sum(m,lb,range(1,n+1)); big=int(np.argmax(sz))+1
                for k in range(1,n+1):
                    if k==big or sz[k-1]>maxsz: continue
                    comp=lb==k
                    ring=ndi.binary_dilation(comp,iterations=2)&~comp
                    best=None;bc=0;tot=0
                    for o in names:
                        if o==nm: continue
                        c=(ring&masks[o]).sum(); tot+=c
                        if c>bc: best,bc=o,c
                    own=(ring&m).sum()
                    if best and bc>0.5*(tot+own) and bc>own:
                        masks[nm]=masks[nm]&~comp; masks[best]=masks[best]|comp
                    elif tot+own==0 and sz[k-1]<drop:
                        masks[nm]=masks[nm]&~comp   # isolated speck in the background
        return masks
    # ---- head accessories hanging in the body layer (earrings, ribbons, feathers): body pieces above the
    #      shoulders that are not connected to the main body mass move with the head ----
    chin=info['chin']
    lbb,nb_=ndi.label(body)
    if nb_>1:
        szb=ndi.sum(body,lbb,range(1,nb_+1)); mainb=int(np.argmax(szb))+1
        com=ndi.center_of_mass(body,lbb,range(1,nb_+1))
        for k in range(1,nb_+1):
            if k==mainb: continue
            if com[k-1][0]<chin+0.6*h and abs(com[k-1][1]-(x+w/2))<1.1*w:
                comp=lbb==k; body&=~comp; face|=comp
    M=merge_fragments({'back':backreal,'side':side,'body':body&~armL&~armR,'armL':armL,'armR':armR,'face':face,'front':front})
    backreal,side,armL,armR,front,face=M['back'],M['side'],M['armL'],M['armR'],M['front'],M['face']
    body=M['body']|armL|armR
    layers={}  # name -> (img, mask_bool for own pixels)
    # partition masks
    bodyown=body&~armL&~armR
    eyes={k:Ly[k][1]&~(G if G is not None else False) for k in ('eyeL','eyeR') if k in Ly}
    faceown=face&~(G if G is not None else False)
    # ---------- images with hidden-area fills ----------
    # back hair: real back hair + head fill, extended 14px under everything above
    bimg=Ly['back_hair'][0]
    above_b=A&~backreal
    ext=ndi.binary_dilation(backreal,iterations=8)&above_b
    bmask=backreal|headfill|ext
    bimg=fill_from(bimg,backreal|headfill,ext)
    bimg=bimg.copy(); bimg[backreal]=a[backreal]
    # body: fill under arms, side hair, face/neck, front hair (within 18px)
    bodyimg=Ly['body'][0]
    # hair over the clothes hides body only where the body really continues under it: near the body edge or
    # with body on both sides of the strand (otherwise the fill would stick out past the collar when hair moves)
    def sandwiched(m,R=40):
        f=m.astype(np.uint8); out=np.zeros_like(m)
        for ax in (0,1):
            lo=ndi.maximum_filter1d(f,R,axis=ax,origin=R//2-1)>0
            hi=ndi.maximum_filter1d(f,R,axis=ax,origin=-(R//2))>0
            out|=lo&hi
        return out
    side_hid=side&(ndi.binary_dilation(bodyown,iterations=4)|sandwiched(bodyown))
    hidden_b=(armL|armR|side_hid)&~bodyown
    under=ndi.binary_dilation(bodyown,iterations=6)&(A|hidden_b)&~bodyown
    bfill=(hidden_b|under)
    bodyimg=fill_from(bodyimg,bodyown,bfill,blur=3)
    bodyimg=bodyimg.copy(); bodyimg[bodyown]=a[bodyown]
    bodymask=bodyown|bfill|(body&~bodyown)
    # arms: extend 5px under upper layers
    def ext_layer(own,img,above,k=5):
        e=ndi.binary_dilation(own,iterations=k)&above
        return fill_from(img,own,e),own|e
    upper_of_arm=side|face|front
    aLimg,aLm=ext_layer(armL,a,upper_of_arm); aRimg,aRm=ext_layer(armR,a,upper_of_arm)
    sideimg,sidem=ext_layer(side,a,front|face,4)
    # face: skin under front hair inside head ellipse, under glasses, under parts
    fimg=Ly['face'][0].copy(); fimg[face]=a[face]
    skin=np.array(info['skin_rgb']).astype(np.uint8)
    ell=np.zeros((H,W),np.uint8)
    cv2.ellipse(ell,(int((info['fx0']+info['fx1'])/2),int((info['ftop']+info['chin'])/2)),(int((info['fx1']-info['fx0'])/2),int((info['chin']-info['ftop'])/2*1.08)),0,0,360,1,-1)
    fore=(ell>0)&front&~face
    fimg[fore]=skin
    if G is not None:
        fimg=cv2.inpaint(fimg[:,:,::-1].copy(),(G&face).astype(np.uint8)*255,4,cv2.INPAINT_TELEA)[:,:,::-1]
    lab_=labd(a); dsk=np.sqrt(((lab_-np.array(info['skin']))**2).sum(2))
    eyezone=np.zeros_like(A)
    for k in ('eyeL','eyeR','browL','browR'):
        if k in Ly: eyezone|=ndi.binary_dilation(Ly[k][1],iterations=3)
    eyezone&=face
    skinpx=face&(dsk<14)&~eyezone
    fimg=smooth_fill(fimg,skinpx,eyezone,blur=4)
    fe,fm=ext_layer(face|fore,fimg,front,5)
    facemask=fm|(G&face if G is not None else False)
    # eyes
    eyeparts={}
    for k in ('eyeL','eyeR'):
        if k not in Ly: continue
        E=Ly[k][1]
        img=a.copy()
        if G is not None and (G&E).any():
            img=cv2.inpaint(img[:,:,::-1].copy(),(G&E).astype(np.uint8)*255,3,cv2.INPAINT_TELEA)[:,:,::-1]
        hp=labd(a)[front].reshape(-1,3).astype(np.float32)
        if len(hp)>20000: hp=hp[np.random.default_rng(0).choice(len(hp),20000,replace=False)]
        _,_,hc=cv2.kmeans(hp,3,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1.0),2,cv2.KMEANS_PP_CENTERS)
        eyeparts[k]=split_eye(img,E,info,hc)
    mouth=Ly['mouth'][1] if 'mouth' in Ly else None
    mo=open_mouth(a,mouth,info) if mouth is not None and mouth.sum()>5 else None
    # ---------- assemble (bottom -> top) ----------
    feather=lambda m: (m.astype(np.uint8)*255)
    def outer(m):
        al=feather(m); edge=m&~ndi.binary_erosion(A,iterations=2); al[edge]=np.minimum(al[edge],af[edge]); return al
    st=[]
    st.append(('뒷머리',bimg,outer(bmask),None))
    st.append(('몸_옷',bodyimg,outer(bodymask),None))
    # ---- neck: hidden neck fill under the chin + visible skin neck below it ----
    lab_n=labd(a); dskn=np.sqrt(((lab_n-np.array(info['skin']))**2).sum(2))
    ecx=(info['fx0']+info['fx1'])/2; fw=info['fx1']-info['fx0']; chin=info['chin']
    top=int(chin-0.30*h); bot=int(chin+0.45*h)
    xs0,xs1=int(ecx-0.30*fw),int(ecx+0.30*fw)
    hid=np.zeros_like(A); hid[top:chin+1,xs0:xs1]=True; hid&=bodymask
    dab=np.sqrt((lab_n[:,:,1]-info['skin'][1])**2+(lab_n[:,:,2]-info['skin'][2])**2)
    cand=Ly['body'][1]&(dab<15)&(lab_n[:,:,0]>0.55*info['skin'][0])&(lab_n[:,:,0]<info['skin'][0]+6)&(lab_n[:,:,1]>=info['skin'][1]-3)&~(armL|armR)
    cand[:chin-2]=False; cand[bot:]=False; cand[:,:xs0]=False; cand[:,xs1:]=False
    real=np.zeros_like(A)
    lb,nn=ndi.label(cand)
    if nn:
        sy=min(H-1,chin+2); seeds=set(np.unique(lb[sy:sy+int(0.1*h),int(ecx-0.12*fw):int(ecx+0.12*fw)]))-{0}
        if seeds:
            real=np.isin(lb,list(seeds))
            real=ndi.binary_opening(real,iterations=1)
            rows=real.sum(1); seg=rows[chin:int(chin+0.10*h)]
            base=np.median(seg[seg>0]) if (seg>0).any() else 0
            for r in range(int(chin+0.05*h),bot):
                if (base and rows[r]>1.4*base) or rows[r]>0.62*fw: real[r:]=False; break
            real=ndi.binary_fill_holes(ndi.binary_closing(real,iterations=2))&bodymask
    neck=hid|real
    if neck.sum()>200:
        ys_=np.where(neck.any(1))[0]; nb=ys_.max()
        nal=neck.astype(np.float32)
        fade=np.clip((nb-np.arange(H))/12.0,0,1)[:,None]   # fade last 12px into the body
        nal=(nal*fade*255).astype(np.uint8)
        st.append(('목',bodyimg,nal,None))
        info['neck_base']=int(nb); info['neck_top']=int(ys_.min())
    st.append(('팔_L',aLimg,outer(aLm),None))
    st.append(('팔_R',aRimg,outer(aRm),None))
    if side.sum()>200: st.append(('옷위_머리카락',sideimg,outer(sidem),None))
    st.append(('얼굴',fe,outer(facemask),None))
    if mouth is not None:
        st.append(('입_다문',a,feather(mouth),'입'))
        if mo:
            for nm in ('입안','혀','윗니','입_테두리'): st.append((nm,mo[nm][0],mo[nm][1],'입/입_벌림'))
    for k,lbl in (('eyeL','눈_L'),('eyeR','눈_R')):
        if k not in eyeparts: continue
        p=eyeparts[k]
        st.append(('흰자',p['sclera'][0],feather(p['sclera'][1]),lbl))
        st.append(('눈동자',p['iris'][0],feather(p['iris'][1]),lbl))
        st.append(('아랫속눈썹',p['lower'][0],feather(p['lower'][1]),lbl))
        st.append(('윗속눈썹',p['upper'][0],feather(p['upper'][1]),lbl))
        st.append(('감은눈',p['closed'][0],p['closed'][1],lbl+'#hidden'))
    for k,lbl in (('browL','눈썹_L'),('browR','눈썹_R')):
        if k in Ly: st.append((lbl,a,feather(Ly[k][1]),None))
    if G is not None and G.sum()>50: st.append(('안경',a,feather(G),None))
    st.append(('앞머리',a,outer(front),None))
    return a,info,st

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        a,info,st=build(i)
        pickle.dump((a,info,st),open(f'/tmp/l2d/cache/st_{i:02d}.pkl','wb'))
        # composite check (all visible except hidden & mouth-open)
        H,W=a.shape[:2]; comp=Image.new('RGBA',(W,H),(236,236,240,255))
        for nm,img,al,grp in st:
            if grp and ('#hidden' in grp or '입_벌림' in grp): continue
            comp.alpha_composite(Image.fromarray(np.dstack([img,al]),'RGBA'))
        diff=np.abs(np.array(comp.convert('RGB')).astype(int)-np.where(info['alpha'][...,None]>127,a,236)).mean()
        comp.convert('RGB').save(f'{OUT}/comp_{i:02d}.jpg',quality=85)
        print(i,len(st),'diff',round(float(diff),2),flush=True)
