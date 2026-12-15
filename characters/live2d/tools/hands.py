import numpy as np,cv2,os,sys,json
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
W,H=1024,1536
def svg(body,defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
def hexc(c): c=np.clip(np.round(c),0,255).astype(int); return '#%02X%02X%02X'%tuple(c)
def smooth_closed(P):
    n=len(P); d=f'M{P[0][0]:.1f},{P[0][1]:.1f}'
    for i in range(n):
        p0,p1,p2,p3=P[i-1],P[i],P[(i+1)%n],P[(i+2)%n]
        c1=p1+(p2-p0)/6; c2=p2-(p3-p1)/6
        d+=f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d+' Z'
def smooth_open(P):
    d=f'M{P[0][0]:.1f},{P[0][1]:.1f}'
    for i in range(len(P)-1):
        p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]
        c1=p1+(p2-p0)/6; c2=p2-(p3-p1)/6
        d+=f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d
CFG={
 11:dict(skin=(247,226,217),nails='gloss',
   L=dict(box=(120,262,1110,1400),seed=(190,1200),cut=[(130,1136),(166,1136),(172,1127),(200,1133),(220,1141),(250,1153)],rule='neutral',dark=26,clip=[(224,300,1100,1165)]),
   R=dict(box=(762,900,1110,1400),seed=(820,1200),cut=[(770,1153),(801,1144),(820,1138),(840,1132),(852,1129),(858,1150),(890,1151)],rule='neutral',dark=26,clip=[(700,789,1100,1165)])),
 14:dict(skin=(237,211,198),nails='matte',
   L=dict(box=(92,236,1150,1460),seed=(150,1250),cut=[(100,1160),(123,1161),(150,1165),(182,1171),(200,1174)],dark=17,skip=75,fore=(131,182),rule='light',
          wall=((237,1130),(168,1420),'left'),taper=40),
   R=dict(box=(796,950,1150,1460),seed=(880,1250),cut=[(815,1175),(832,1172),(860,1167),(890,1162),(910,1160)],dark=17,skip=75,fore=(832,882),rule='light',
          wall=((800,1130),(843,1420),'right'),taper=40)),
}
def make(i):
    P=f'{i:02d}'; cfg=CFG[i]
    base=np.array(Image.open(f'/mnt/project-files/guest_characters/live2d/base/base_{P}.png').convert('RGB')).astype(int)
    lum=base.mean(2); R_,G_,B_=base[...,0],base[...,1],base[...,2]
    sk=np.array(cfg['skin'],float)
    SKIN=hexc(sk); SH=hexc(sk*[.93,.853,.833]); SH2=hexc(sk*[.849,.714,.679]); LINE=hexc(sk*[.574,.402,.381]); HI=hexc(np.minimum(255,sk*1.01+[2,6,7]))
    yy,xx=np.mgrid[0:H,0:W]; out={}; masks={}
    for side in ('L','R'):
        c=cfg[side]; x0,x1,y0,y1=c['box']
        if c['rule']=='neutral':
            fg=((G_-R_)<6)&(np.abs(B_-R_)<12)&(lum<100)
        else:
            fg=lum<150
        box=np.zeros((H,W),bool); box[y0:y1,x0:x1]=True; fg&=box
        if 'wall' in c:
            (ax,ay),(bx,by),keep=c['wall']; wx=ax+(yy-ay)*(bx-ax)/(by-ay)
            fg&=(xx<wx-2) if keep=='left' else (xx>wx+2)
        cut=np.array(c['cut'],float); cy=np.interp(np.arange(W),cut[:,0],cut[:,1])
        fg&=yy>=cy[None,:]-3
        lb,_=ndi.label(fg); m=lb==lb[c['seed'][1],c['seed'][0]]
        m=ndi.binary_closing(m,iterations=1)
        holes=ndi.binary_fill_holes(m)&~m; hl,hn=ndi.label(holes)
        for k in range(1,hn+1):
            if (hl==k).sum()<80: m|=hl==k
        m=ndi.binary_opening(m,iterations=1)
        lb_,_=ndi.label(m); m=lb_==lb_[c['seed'][1],c['seed'][0]]
        m&=yy>=cy[None,:]
        glove=m.copy()
        if 'fore' in c:
            # wrist: taper from the forearm width at the glove top to the glove width taper px lower
            fl,fr=c['fore']; top=int(np.where(m.any(1))[0].min())
            for y in range(top,top+c['taper']):
                xs=np.where(m[y])[0]
                if len(xs)==0: continue
                t=(y-top)/c['taper']; t=t*t*(3-2*t)
                l=fl+(xs.min()-fl)*t; r=fr+(xs.max()-fr)*t
                m[y,:]=False; m[y,int(np.ceil(l)):int(r)+1]=True
            m&=yy>=cy[None,:]
        for (a0,a1,b0,b1) in c.get('clip',[]): m[b0:b1,a0:a1]=False
        mf=m.astype(np.float32); top0=int(np.where(m.any(1))[0].min())
        g1=cv2.GaussianBlur(mf,(0,0),1.3); g2=cv2.GaussianBlur(mf,(0,0),3.5)
        wgt=np.clip((np.arange(H)-top0-50)/30,0,1)[:,None]
        ms=(g2*(1-wgt)+g1*wgt)>0.5; ms&=yy>=cy[None,:]
        masks[side]=(ms,glove)
        cs,_=cv2.findContours(ms.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cc=max(cs,key=cv2.contourArea)
        cc=cv2.approxPolyDP(cc,1.0,True)[:,0,:].astype(float)
        body=smooth_closed(cc)
        csA,hier=cv2.findContours(ms.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
        holes_d=''
        for hc,hh in zip(csA,hier[0]):
            if hh[3]>=0 and cv2.contourArea(hc)>40:
                holes_d+=' '+smooth_closed(cv2.approxPolyDP(hc,1.0,True)[:,0,:].astype(float))
        body+=holes_d
        oncut=np.array([abs(p[1]-cy[int(round(p[0]))])<2.2 for p in cc])
        k0=int(np.argmax(oncut))
        while oncut[k0%len(cc)]: k0+=1
        run=[cc[(k0+j)%len(cc)] for j in range(len(cc)) if not oncut[(k0+j)%len(cc)]]
        outline=smooth_open(np.asarray(run,float))+holes_d
        # finger separation lines: very dark strokes inside the glove
        er=ndi.binary_erosion(ms,iterations=3); top=np.where(ms.any(1))[0].min()
        dark=(lum<c.get('dark',22))&er; dark[:top+c.get('skip',45)]=False
        sk_=skeletonize(dark)
        nb=ndi.convolve(sk_.astype(int),np.ones((3,3),int),mode='constant')-1
        br=sk_&(nb>2)
        seg=sk_&~br
        lb2,n2=ndi.label(seg,structure=np.ones((3,3))); paths=[]
        for k in range(1,n2+1):
            ys,xs=np.where(lb2==k)
            if len(xs)<9: continue
            pts=set(zip(xs,ys))
            # walk from an endpoint
            def nbrs(p): return [(p[0]+dx,p[1]+dy) for dx in(-1,0,1) for dy in(-1,0,1) if (dx or dy) and (p[0]+dx,p[1]+dy) in pts]
            ends=[p for p in pts if len(nbrs(p))<=1]
            cur=ends[0] if ends else next(iter(pts)); seen={cur}; seq=[cur]
            while True:
                nx=[q for q in nbrs(cur) if q not in seen]
                if not nx: break
                cur=nx[0]; seen.add(cur); seq.append(cur)
            if len(seq)<9: continue
            q=cv2.approxPolyDP(np.array(seq,np.float32).reshape(-1,1,2),0.9,False)[:,0,:]
            if len(q)>=2: paths.append(smooth_open(np.asarray(q,float)))
        crease=' '.join(paths)
        # fingertips
        cs3,_=cv2.findContours(ms.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); q=max(cs3,key=cv2.contourArea)[:,0,:]
        ybot=np.where(ms.any(1))[0].max(); tips=[]; n=len(q)
        for j in range(n):
            y=q[j][1]
            if y<ybot-80: continue
            win=[q[(j+k)%n][1] for k in range(-9,10)]
            if y==max(win) and all(abs(t[0]-q[j][0])>7 for t in tips): tips.append((int(q[j][0]),int(y),j))
        nails=''
        for x,y,j in tips:
            p=q[(j-8)%n]; r=q[(j+8)%n]; mid=((p[0]+r[0])/2,(p[1]+r[1])/2)
            vx,vy=x-mid[0],y-mid[1]; ln=max(1e-3,np.hypot(vx,vy)); vx,vy=vx/ln,vy/ln
            ncx,ncy=x-vx*4.5,y-vy*4.5; ang=np.degrees(np.arctan2(vy,vx))-90
            if cfg['nails']=='gloss':
                nails+=(f'<g transform="translate({ncx:.1f} {ncy:.1f}) rotate({ang:.1f})"><ellipse rx="2.6" ry="3.6" fill="#F6D9D3" stroke="#C99A92" stroke-width="0.6"/>'
                        f'<ellipse cx="-0.7" cy="-0.9" rx="0.9" ry="1.6" fill="#FFFFFF" opacity="0.9"/><ellipse cx="0.9" cy="1.6" rx="0.5" ry="0.6" fill="#FFFFFF" opacity="0.6"/></g>')
            else:
                nails+=f'<g transform="translate({ncx:.1f} {ncy:.1f}) rotate({ang:.1f})"><ellipse rx="2.6" ry="3.5" fill="#E2B7A8" stroke="#BE8E80" stroke-width="0.5"/></g>'
        xs_=np.where(ms.any(0))[0]; lx,rx=(xs_.min(),xs_.max()) if side=='L' else (xs_.max(),xs_.min())
        topy=float(np.where(ms.any(1))[0].min())
        defs=(f'<linearGradient id="hg{side}" x1="{lx}" y1="0" x2="{rx}" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{HI}"/><stop offset="0.55" stop-color="{SKIN}"/><stop offset="1" stop-color="{SH}"/></linearGradient>'
              f'<linearGradient id="hs{side}" x1="0" y1="{topy-3:.0f}" x2="0" y2="{topy+39:.0f}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{SH2}" stop-opacity="0.7"/><stop offset="1" stop-color="{SH2}" stop-opacity="0"/></linearGradient>')
        shadow=f'<path id="sleeve_shadow" fill-rule="evenodd" d="{body}" fill="url(#hs{side})"/>' if c['rule']=='neutral' else f'<path id="sleeve_shadow" fill-rule="evenodd" d="{body}" fill="url(#hs{side})" opacity="0.35"/>'
        out[f'{P}_hand_bare_{side}']=svg(f'<path id="hand_fill" fill-rule="evenodd" d="{body}" fill="url(#hg{side})"/>{shadow}<path id="hand_outline" d="{outline}" fill="none" stroke="{LINE}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/><path id="finger_lines" d="{crease}" fill="none" stroke="{LINE}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.8"/><g id="nails">{nails}</g>',defs)
        print(P,side,'tips',[(t[0],t[1]) for t in tips],'lines',len(paths),'area',int(ms.sum()))
    od=f'/tmp/figparts/{P}/svg'; os.makedirs(od,exist_ok=True)
    for k,v in out.items(): open(f'{od}/{k}.svg','w').write(v)
    np.save(f'/tmp/figparts/{P}/glove.npy',masks['L'][1]|masks['R'][1]|masks['L'][0]|masks['R'][0])
for i in map(int,sys.argv[1:]): make(i)
