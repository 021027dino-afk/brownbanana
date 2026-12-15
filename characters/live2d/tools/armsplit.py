import pickle,numpy as np,cv2,json,sys,os
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
W,H=1024,1536
CFG=json.load(open('/tmp/scripts/armsplit_cfg.json'))
def poly_mask(pts):
    im=Image.new('L',(W,H),0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts],fill=255); return np.array(im)>0
def run(i,preview=True):
    P=f'{i:02d}'; cfg=CFG[P]
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/v4_{P}.pkl','rb'))
    Ly={nm:(img,al) for nm,img,al,g in st}
    # composite of body + arm fragments = the layer content the arm is cut from
    comp=np.zeros((H,W,4),np.float32)
    for nm in ['몸_옷','팔_L','팔_R']:
        img,al=Ly[nm]; A=al.astype(np.float32)/255
        comp[...,:3]=comp[...,:3]*(1-A[...,None])+img.astype(np.float32)*A[...,None]; comp[...,3]=comp[...,3]*(1-A)+A
    base_a=comp[...,3]
    yy,xx=np.mgrid[0:H,0:W]
    out={}
    for side in ('L','R'):
        c=cfg[side]
        pm=poly_mask(c['poly'])
        arm=pm&(base_a>0.02)
        # rounded 15px overlap beyond the shoulder cut line
        (x0,y0),(x1,y1)=c['shoulder']
        nx,ny=-(y1-y0),(x1-x0); n=np.hypot(nx,ny); nx,ny=nx/n,ny/n
        if c.get('flip'): nx,ny=-nx,-ny
        sd=(xx-x0)*nx+(yy-y0)*ny  # signed distance from the shoulder line; >0 = torso side
        t=((xx-x0)*(x1-x0)+(yy-y0)*(y1-y0))/n**2
        dist=ndi.distance_transform_edt(~arm)
        ov=(dist<=15)&(sd>0)&(sd<=15)&(t>-0.05)&(t<1.05)&(base_a>0.02)
        ov=ndi.binary_opening(ov,iterations=2)
        armf=arm|ov
        # soften the cut edges only (keep the layer's own alpha elsewhere)
        cutedge=pm.astype(np.float32)
        cutedge=cv2.GaussianBlur(cutedge,(0,0),0.8)
        ovs=cv2.GaussianBlur(ov.astype(np.float32),(0,0),2.5)  # rounded, feathered overlap end
        alpha=np.maximum(np.minimum(cutedge,1)*base_a*pm.astype(np.float32)+0*ovs, np.minimum(ovs*1.6,1)*base_a*(sd>0))
        alpha=np.clip(alpha,0,1)
        rgba=np.dstack([comp[...,:3],alpha*255]).clip(0,255).astype(np.uint8)
        out[side]=(rgba,arm,pm)
    # body fill: area of the body silhouette that the arms covered, filled from surrounding coat/torso colors
    fillreg=np.zeros((H,W),bool)
    for side in ('L','R'):
        fillreg|=out[side][1]&poly_mask(cfg[side]['fill'])
    body_rest=(base_a>0.5)&~(out['L'][1]|out['R'][1])
    src=comp[...,:3].clip(0,255).astype(np.uint8)
    near=ndi.distance_transform_edt(~body_rest)<=cfg.get('fill_reach',45)
    fillreg&=near
    fillreg=ndi.binary_opening(fillreg,iterations=2)
    lin=np.array(cfg['lining'],np.float32)
    ys=np.where(fillreg.any(1))[0]; ytop,ybot=ys.min(),ys.max()
    g=np.clip((yy-ytop)/max(1,ybot-ytop),0,1)
    fk=cfg.get('fill_k',[0.50,0.22]); k=(fk[0]+fk[1]*g)[...,None]
    # a touch darker right next to what stays on the body (contact shadow)
    db=ndi.distance_transform_edt(~body_rest); k=k*np.clip(0.8+0.2*(db/12),0.8,1.0)[...,None]
    fillimg=(lin*k).clip(0,255).astype(np.uint8)
    # soft fabric folds: low-frequency noise
    rng=np.random.default_rng(i); nz=cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),9); nz/=nz.std()+1e-6
    fillimg=(fillimg.astype(np.float32)*(1+0.05*nz[...,None])).clip(0,255).astype(np.uint8)
    if cfg.get('fill_mode')=='inpaint':
        work=src.copy(); known=body_rest&~ndi.binary_dilation(~body_rest,iterations=2)
        hole=(~known&ndi.binary_dilation(fillreg,iterations=8)).astype(np.uint8)*255
        ip=cv2.inpaint(work,hole,15,cv2.INPAINT_TELEA)
        ip=cv2.GaussianBlur(ip,(0,0),3.0).astype(np.float32)
        kk=np.clip(0.80+0.12*(db/20),0.8,0.92)[...,None]
        fillimg=(ip*kk).clip(0,255).astype(np.uint8)
    fa=cv2.GaussianBlur(fillreg.astype(np.float32),(0,0),0.8)
    # rim line along the fill outline
    edge=fillreg&~ndi.binary_erosion(fillreg,iterations=2)&~ndi.binary_dilation(body_rest,iterations=3)
    fillimg[edge]=(fillimg[edge]*0.45).astype(np.uint8)
    body_fill=np.dstack([fillimg,(fa*255).astype(np.uint8)])
    od=f'/tmp/figparts/{P}/png'; os.makedirs(od,exist_ok=True)
    Image.fromarray(out['L'][0],'RGBA').save(f'{od}/{P}_arm_L.png')
    Image.fromarray(out['R'][0],'RGBA').save(f'{od}/{P}_arm_R.png')
    Image.fromarray(body_fill,'RGBA').save(f'{od}/{P}_body_fill.png')
    if preview:
        def onbg(rgba,bg=(70,190,110)):
            c=Image.new('RGBA',(W,H),bg+(255,)); c.alpha_composite(Image.fromarray(rgba,'RGBA')); return c
        # 1) body without arms + body_fill, 2) arms only, 3) full reassembly with arms rotated a bit
        rest=np.dstack([src,(base_a*255*~(out['L'][1]|out['R'][1])).astype(np.uint8)])
        p1=onbg(rest); p1b=onbg(rest); p1b.alpha_composite(Image.fromarray(body_fill,'RGBA'))
        p2=onbg(out['L'][0]); p2.alpha_composite(Image.fromarray(out['R'][0],'RGBA'))
        p3=p1b.copy()
        for side,ang in (('L',-6),('R',6)):
            (x0,y0),(x1,y1)=cfg[side]['shoulder']; pc=((x0+x1)/2,(y0+y1)/2)
            im=Image.fromarray(out[side][0],'RGBA').rotate(ang,center=pc,resample=Image.BICUBIC)
            p3.alpha_composite(im)
        tiles=[t.convert('RGB').resize((341,512)) for t in (p1,p1b,p2,p3)]
        S=Image.new('RGB',(341*4,512)); [S.paste(t,(k*341,0)) for k,t in enumerate(tiles)]
        S.save(f'/tmp/armsplit_{P}.jpg',quality=88)
for i in map(int,sys.argv[1:]): run(i)
