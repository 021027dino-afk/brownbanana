import sys, os, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
from rembg import new_session, remove

BASE='/tmp/l2d/base'; OUT='/tmp/l2d/out'; DBG='/tmp/l2d/dbg'
os.makedirs(OUT,exist_ok=True)
casc=cv2.CascadeClassifier('/tmp/l2d/models/lbpcascade_animeface.xml')
sam=new_session('sam'); seg=new_session('isnet-anime')

def face_box(bgr):
    g=cv2.equalizeHist(cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY))
    f=casc.detectMultiScale(g,1.05,4,minSize=(100,100))
    f=sorted(f,key=lambda b:b[1])[0]
    return [int(v) for v in f]

def largest_cc(m, seed=None):
    lab,n=ndi.label(m)
    if n==0: return m
    if seed is not None and lab[seed[1],seed[0]]>0: return lab==lab[seed[1],seed[0]]
    sz=ndi.sum(m,lab,range(1,n+1)); return lab==(1+int(np.argmax(sz)))

def run(i, overrides={}):
    im=Image.open(f'{BASE}/base_{i:02d}.png').convert('RGB'); a=np.array(im); H,W=a.shape[:2]
    bgr=a[:,:,::-1].copy()
    x,y,w,h=overrides.get('box') or face_box(bgr)
    R=lambda u,v:[int(x+u*w),int(y+v*h)]
    pt=lambda u,v,l:{'type':'point','label':l,'data':R(u,v)}
    box=lambda u0,v0,u1,v1:{'type':'rectangle','label':1,'data':R(u0,v0)+R(u1,v1)}
    # character alpha
    alpha=np.array(remove(im,session=seg,only_mask=True))
    A=alpha>127
    P=sam.prepare_image(im)
    pred=lambda p:np.array(P.predict(sam_prompt=p)[0])>127
    hairp=overrides.get('hair',[pt(0.5,-0.1,1),pt(0.06,0.45,1),pt(0.94,0.45,1),pt(0.5,0.6,0),pt(0.38,0.65,0),pt(0.5,1.45,0)])
    hair=pred(hairp)&A
    face0=pred([box(0.12,0.12,0.88,1.02),pt(0.38,0.62,1),pt(0.62,0.62,1),pt(0.5,-0.1,0),pt(0.5,1.35,0)])&A
    lab=cv2.cvtColor(a,cv2.COLOR_RGB2LAB).astype(np.int16)
    cx,cy=R(0.36,0.63); sk=np.median(lab[cy-6:cy+6,cx-6:cx+6].reshape(-1,3),0)
    dist=np.sqrt(((lab-sk)**2).sum(2))
    core=ndi.binary_erosion(face0&~hair&(dist<int(overrides.get('skin_t',24))),iterations=1)
    core=largest_cc(core,R(0.38,0.62))
    core=ndi.binary_fill_holes(core)
    face=ndi.binary_dilation(core,iterations=3)&A&~hair
    ys=np.where(face.any(1))[0]; ftop,chin=ys.min(),ys.max()
    fx=np.where(face.any(0))[0]; fx0,fx1=fx.min(),fx.max()
    # ears / glasses / head accessories -> face layer
    hz=np.zeros_like(A); hz[:int(ftop+0.68*(chin-ftop)), max(0,fx0-int(0.09*w)):fx1+int(0.09*w)]=True
    hz[:int(y+0.42*h), max(0,fx0-int(0.32*w)):fx1+int(0.32*w)]=True
    hp=lab[hair&(np.arange(H)[:,None]<chin)].reshape(-1,3).astype(np.float32)
    if len(hp)>50000: hp=hp[np.random.default_rng(0).choice(len(hp),50000,replace=False)]
    _,_,cent=cv2.kmeans(hp,4,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1.0),3,cv2.KMEANS_PP_CENTERS)
    hdist=np.min(np.stack([np.sqrt(((lab-c)**2).sum(2)) for c in cent]),0)
    hcol=cent[0]
    rowsm=(np.arange(H)[:,None]<chin)
    eyeband=np.zeros_like(A); eyeband[int(y+0.30*h):int(y+0.60*h), max(0,fx0):fx1]=True
    addh=A&(hdist<26)&(hdist<dist)&~ndi.binary_dilation(core,iterations=4)&rowsm&~eyeband
    addh=ndi.binary_opening(addh,iterations=1)
    hair=hair|addh
    # long hair below the chin: hair-coloured pixels connected to the hair mask
    t2=float(overrides.get('long_t',16))
    cand=A&(hdist<t2)&~rowsm&~ndi.binary_dilation(core,iterations=4)
    cand=ndi.binary_opening(cand,iterations=2)
    lab2,n2=ndi.label(cand|hair)
    ids=set(np.unique(lab2[hair]))-{0}
    grown=np.isin(lab2,list(ids))&cand
    hair=hair|grown
    face=face&~hair
    extra=hz&A&~hair&~face
    le,ne=ndi.label(extra)
    if ne:
        near=set(np.unique(le[ndi.binary_dilation(face,iterations=5)&extra]))-{0}
        com=ndi.center_of_mass(extra,le,range(1,ne+1))
        keep=[k for k in range(1,ne+1) if k in near or com[k-1][0]<y+0.42*h]
        face=face|np.isin(le,keep)
    filled=ndi.binary_fill_holes(face)
    nonskin=filled&(dist>26)&~hair&~((hdist<20)&(lab[:,:,0]>90)&~eyeband)
    nonskin=ndi.binary_opening(nonskin,iterations=1)
    def boxm(u0,v0,u1,v1):
        m=np.zeros_like(A); (X0,Y0),(X1,Y1)=R(u0,v0),R(u1,v1); m[max(Y0,0):Y1,max(X0,0):X1]=True; return m
    def comp_in(m,minn=30):
        lab_,n=ndi.label(ndi.binary_dilation(m,iterations=2))
        if n==0: return None
        sz=ndi.sum(m,lab_,range(1,n+1)); k=int(np.argmax(sz))
        return (lab_==k+1)&ndi.binary_dilation(m,iterations=2) if sz[k]>=minn else None
    parts={}
    yy,xx=np.mgrid[:H,:W]
    def eye(u0,u1):
        bm=nonskin&boxm(u0,0.30,u1,0.58)
        dk=bm&(lab[:,:,0]<110)
        if dk.sum()<30: dk=bm
        if bm.sum()<150: return None
        ys_,xs_=np.where(dk); ex,ey=xs_.mean(),ys_.mean()
        ell=(((xx-ex)/(0.15*w))**2+((yy-ey-0.01*h)/(0.085*h))**2)<=1
        return comp_in(bm&ell,150)
    eL=eye(0.10,0.48); eR=eye(0.52,0.90)
    if eL is not None: parts['eyeL']=eL
    if eR is not None: parts['eyeR']=eR
    eb=max([np.where(e.any(1))[0].max() for e in (eL,eR) if e is not None] or [int(y+0.5*h)])
    v0=(eb+0.22*(chin-eb)-y)/h; v1=(chin-0.12*(chin-eb)-y)/h
    raw=filled&(dist>22)&~hair
    mo=comp_in(raw&boxm(0.38,v0,0.62,v1),12)
    if mo is not None and mo.sum()<0.02*w*h: parts['mouth']=mo
    for nm,e,(u0,u1) in [('browL',eL,(0.10,0.48)),('browR',eR,(0.52,0.90))]:
        if e is None: continue
        ey0=(np.where(e.any(1))[0].min()-y)/h
        b=comp_in(nonskin&~e&boxm(u0,max(0.05,ey0-0.15),u1,ey0-0.005),40)
        if b is not None:
            bys,bxs=np.where(b); el=(bxs.max()-bxs.min()+1)/(bys.max()-bys.min()+1)
            if el>2.2 and lab[:,:,0][b].mean()<0.75*sk[0]: parts[nm]=b
    for nm in parts: parts[nm]=ndi.binary_dilation(parts[nm],iterations=1)&filled&~hair
    allparts=np.zeros_like(A)
    for m in parts.values(): allparts|=m
    face=face|allparts
    facel=face&~allparts
    # front vs back hair: ellipse zone around head
    fy1=chin
    ecx=(fx0+fx1)/2; ecy=y+0.25*h; rx=(fx1-fx0)/2+0.12*w; ry=(fy1-ecy)+0.02*h
    yy,xx=np.mgrid[:H,:W]
    zone=(((xx-ecx)/rx)**2+((np.minimum(yy,ecy)-ecy)/ry)**2*0+((np.maximum(yy,ecy)-ecy)/ry)**2)<=1
    zone&=np.abs(xx-ecx)<=rx
    front=hair&zone; back=hair&~zone
    body=A&~hair&~face
    # ---- fills for hidden areas ----
    # face skin under parts
    fimg=a.copy()
    fimg=cv2.inpaint(fimg[:,:,::-1].copy(),(allparts).astype(np.uint8)*255,7,cv2.INPAINT_TELEA)[:,:,::-1]
    # back hair: head silhouette behind face/front hair
    hd=np.median(a[back|front].reshape(-1,3),0) if (back|front).any() else np.array([40,40,40])
    head=np.zeros((H,W),np.uint8)
    cv2.ellipse(head,(int((fx0+fx1)/2),int(y+0.42*h)),(int((fx1-fx0)/2*1.02),int(0.55*h)),0,0,360,1,-1)
    headfill=(head>0)&~back&~body
    # dark shade of hair
    bimg=a.copy(); bimg[headfill]=(hd*0.8).astype(np.uint8)
    backm=back|headfill
    # body: neck under the face (lower half of face)
    nimg=a.copy()
    neck=(face|front)&(np.arange(H)[:,None]>y+0.55*h)&(np.abs(xx-ecx)<0.22*w)
    ncol=np.median(a[body&(np.arange(H)[:,None]>fy1)&(np.arange(H)[:,None]<fy1+0.15*h)&(dist<25)].reshape(-1,3),0) if (body&(dist<25)).any() else a[cy,cx]
    nimg[neck]=(np.array(ncol)*0.92).astype(np.uint8)
    bodym=body|neck
    layers=[('back_hair',bimg,backm),('body',nimg,bodym),('face',fimg,facel|allparts)]
    for nm in ['mouth','browL','browR','eyeL','eyeR']:
        if nm in parts: layers.append((nm,a,parts[nm]))
    layers.append(('front_hair',a,front))
    # soften alpha edges using original alpha on outer boundary
    res=[]
    af=alpha.astype(np.float32)/255
    for nm,img,m in layers:
        al=(m.astype(np.float32))
        # outer edges keep original matte
        outer=m&~ndi.binary_erosion(A,iterations=2)
        al=np.where(outer,af,al)
        res.append((nm,img,(al*255).astype(np.uint8)))
    skin_rgb=np.median(a[cy-6:cy+6,cx-6:cx+6].reshape(-1,3),0)
    info=dict(box=[x,y,w,h],parts=list(parts.keys()),skin=sk.tolist(),skin_rgb=skin_rgb.tolist(),chin=int(chin),ftop=int(ftop),fx0=int(fx0),fx1=int(fx1),alpha=alpha,ecx=float(ecx),ecy=float(ecy))
    return a,res,info

NAMES={'back_hair':'뒷머리','body':'몸_옷','face':'얼굴','mouth':'입','browL':'눈썹_L','browR':'눈썹_R','eyeL':'눈_L','eyeR':'눈_R','front_hair':'앞머리'}
COL={'back_hair':(120,60,200),'body':(60,160,220),'face':(250,200,170),'mouth':(230,40,80),'browL':(40,120,40),'browR':(40,120,40),'eyeL':(255,230,0),'eyeR':(255,140,0),'front_hair':(220,60,220)}

def debug(i,a,res,info):
    H,W=a.shape[:2]; x,y,w,h=info['box']
    seg=np.full_like(a,235)
    for nm,img,al in res:
        m=al>127; seg[m]=COL[nm]
    over=(a*0.45+seg*0.55).astype(np.uint8)
    c=lambda z:z[max(0,y-160):min(H,y+h+520), max(0,x-260):x+w+260]
    Image.fromarray(np.hstack([c(a),c(over)])).save(f'{DBG}/part_{i:02d}.jpg',quality=80)
    z=lambda q:q[max(0,y-60):y+h+40, max(0,x-60):x+w+60]
    Image.fromarray(np.hstack([z(a),z(over)])).resize((520,int(520*(h+100)/(2*(w+120))))).save(f'{DBG}/face_{i:02d}.jpg',quality=85)

if __name__=='__main__':
    OV=json.load(open('/tmp/scripts/l2d_overrides.json')) if os.path.exists('/tmp/scripts/l2d_overrides.json') else {}
    for i in map(int,sys.argv[1:]):
        a,res,info=run(i,OV.get(str(i),{})); debug(i,a,res,info); print(i,info)
