import sys,pickle,math,numpy as np,cv2
from PIL import Image
OUT='/tmp/l2d/out2'
def wmap(H,W,pivot,theta_fn,dx_fn=None):
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    th=np.deg2rad(theta_fn(yy)).astype(np.float32)
    c,s=np.cos(-th),np.sin(-th)
    px,py=pivot
    X=xx-px; Y=yy-py
    if dx_fn is not None: X=X-dx_fn(yy)
    mx=c*X-s*Y+px; my=s*X+c*Y+py
    return mx.astype(np.float32),my.astype(np.float32)
def warp(rgba,maps):
    return cv2.remap(rgba,maps[0],maps[1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def render(i,N=24,size=340,only=None,save=True):
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/st_{i:02d}.pkl','rb'))
    H,W=a.shape[:2]; x,y,w,h=info['box']; chin=info['chin']
    # crop region (head+upper body) to keep it fast
    cw=int(2.4*w); ch=int(cw*1.25); cx0=max(0,int(x+w/2-cw/2)); cy0=max(0,y-int(0.35*h))
    cx1=min(W,cx0+cw); cy1=min(H,cy0+ch)
    Hc,Wc=cy1-cy0,cx1-cx0
    L=[(nm,np.dstack([img,al])[cy0:cy1,cx0:cx1].copy(),grp) for nm,img,al,grp in st]
    nb=info.get('neck_base',int(chin+0.3*h))
    piv=(x+w/2-cx0, nb-cy0)
    chin_c=chin-cy0
    head={'얼굴','입_다문','입안','혀','윗니','입_테두리','흰자','눈동자','아랫속눈썹','윗속눈썹','감은눈','눈썹_L','눈썹_R','안경'}
    frames=[]
    for f in (only if only is not None else range(N)):
        t=f/N
        th=6*math.sin(2*math.pi*t)
        sway=lambda yy: 4*math.sin(2*math.pi*t-0.9)*np.clip((yy-chin_c)/(1.5*h),0,1)
        hairw=lambda yy,lo: th*np.clip(1-(yy-(chin_c-0.2*h))/(2.0*h)*(1-lo),lo,1)
        blink=f in (7,8,19)
        mopen=(f//3)%4==1
        look=2.5*math.sin(2*math.pi*t*2)
        # body transform (applied last to everything): tiny lean + breathing
        bp=(Wc/2,Hc*1.6)
        breath=1+0.008*math.sin(2*math.pi*t*2)
        bth=0.12*th; rel=th-bth
        M_body=wmap(Hc,Wc,bp,lambda yy: np.full_like(yy,bth))
        M_body=(M_body[0],(M_body[1]-bp[1])/breath+bp[1])
        nbc=nb-cy0
        def sstep(e0,e1,yy):
            u=np.clip((yy-e0)/max(1.0,e1-e0),0,1); return 1-(u*u*(3-2*u))
        # relative head rotation, same pivot for head / neck / every hair layer
        M_head=wmap(Hc,Wc,piv,lambda yy: np.full_like(yy,rel))
        M_neck=wmap(Hc,Wc,piv,lambda yy: rel*sstep(chin_c,nbc,yy))
        M_hair=wmap(Hc,Wc,piv,lambda yy: rel*sstep(chin_c-0.05*h,chin_c+0.75*h,yy))
        canvas=np.zeros((Hc,Wc,4),np.float32); canvas[...,:3]=(236,236,240); canvas[...,3]=255
        for nm,rgba,grp in L:
            g=grp or ''
            if '#hidden' in g and not blink: continue
            if blink and nm in ('흰자','눈동자','아랫속눈썹','윗속눈썹'): continue
            if '입_벌림' in g and not mopen: continue
            if nm=='입_다문' and mopen: continue
            src=rgba
            if nm=='눈동자':
                src=np.roll(src,int(round(look)),axis=1)
                # keep iris inside sclera
                scl=[r for n2,r,g2 in L if n2=='흰자' and g2==grp]
                if scl: src=src.copy(); src[...,3]=np.minimum(src[...,3],scl[0][...,3])
            if nm in head: o=warp(warp(src,M_head),M_body)
            elif nm in ('앞머리','뒷머리','옷위_머리카락'): o=warp(warp(src,M_hair),M_body)
            elif nm=='목': o=warp(warp(src,M_neck),M_body)
            elif nm.startswith('팔'):
                s_=1 if nm=='팔_L' else -1
                swing=1.2*s_*math.sin(2*math.pi*t+0.5)
                ys,xs=np.where(rgba[...,3]>0)
                if len(xs):
                    top=ys.min(); sp=(np.median(xs[ys<top+20]),top)
                    ln=max(1.0,ys.max()-top)
                    Ma=wmap(Hc,Wc,sp,lambda yy: swing*np.clip((yy-top-0.15*ln)/(0.85*ln),0,1))
                    o=warp(warp(src,Ma),M_body)
                else: o=warp(src,M_body)
            else: o=warp(src,M_body)
            al=o[...,3:4].astype(np.float32)/255
            canvas[...,:3]=canvas[...,:3]*(1-al)+o[...,:3]*al
        fr=Image.fromarray(canvas[...,:3].clip(0,255).astype(np.uint8)).resize((size,int(size*Hc/Wc)),Image.LANCZOS)
        frames.append(fr)
    if save: frames[0].save(f'{OUT}/motion_{i:02d}.gif',save_all=True,append_images=frames[1:],duration=80,loop=0)
    return frames
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        fr=render(i); print(i,flush=True)
