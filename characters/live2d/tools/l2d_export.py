import sys, os, json, numpy as np
sys.path.insert(0,'/tmp/scripts')
from PIL import Image, ImageDraw, ImageFont
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
import l2d
OUT='/tmp/l2d/out'; os.makedirs(OUT,exist_ok=True)
OV=json.load(open('/tmp/scripts/l2d_overrides.json'))
KN={'back_hair':'뒷머리','body':'몸_옷','face':'얼굴','mouth':'입','browL':'눈썹_L','browR':'눈썹_R','eyeL':'눈_L','eyeR':'눈_R','front_hair':'앞머리'}
FONT='/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/'
def font(sz):
    for f in ['Pretendard-Bold.otf','Pretendard-SemiBold.otf']:
        p=FONT+f
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    import glob; return ImageFont.truetype(sorted(glob.glob(FONT+'*retendard*'))[0],sz)

def rgba(img,al):
    o=np.dstack([img,al]); return Image.fromarray(o,'RGBA')

def head_motion(a,res,info,i):
    # small proof: head tilt + blink, layers only
    x,y,w,h=info['box']; H,W=a.shape[:2]
    pivot=(x+w/2, y+h*1.02)
    headset={'back_hair','face','mouth','browL','browR','eyeL','eyeR','front_hair'}
    frames=[]
    import math
    N=16
    for f in range(N):
        ang=6*math.sin(2*math.pi*f/N)
        blink = 1.0 if f not in (5,6,13) else (0.15 if f in (6,) else 0.5)
        if f==13: blink=0.15
        canvas=Image.new('RGBA',(W,H),(236,236,240,255))
        for nm,img,al in res:
            L=rgba(img,al)
            if nm.startswith('eye') and blink<1:
                bb=L.getbbox()
                if bb:
                    c=L.crop(bb); nh=max(1,int(c.height*blink))
                    c=c.resize((c.width,nh)); L=Image.new('RGBA',(W,H)); L.paste(c,(bb[0],bb[1]+int((bb[3]-bb[1])*0.55)-nh//2))
            if nm in headset:
                L=L.rotate(ang,resample=Image.BICUBIC,center=pivot)
            elif nm=='body':
                L=L.rotate(ang*0.15,resample=Image.BICUBIC,center=(W/2,H))
            canvas.alpha_composite(L)
        cw=int(2.3*w); ch=int(cw*1.15); cx0=max(0,int(x+w/2-cw/2)); cy0=max(0,y-int(0.35*h))
        fr=canvas.crop((cx0,cy0,cx0+cw,cy0+ch)).convert('RGB').resize((340,int(340*1.15)),Image.LANCZOS)
        frames.append(fr)
    frames[0].save(f'{OUT}/motion_test_{i:02d}.gif',save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=False)

def breakdown(a,res,i,title):
    # exploded view: each layer on checker tile
    tiles=[]
    tw,th=200,300
    chk=Image.new('RGB',(tw,th),(255,255,255)); d=ImageDraw.Draw(chk)
    for yy in range(0,th,16):
        for xx in range(0,tw,16):
            if (xx//16+yy//16)%2: d.rectangle([xx,yy,xx+15,yy+15],fill=(226,226,232))
    order=['back_hair','body','face','eyeL','eyeR','browL','browR','mouth','front_hair']
    dd={nm:(img,al) for nm,img,al in res}
    for nm in order:
        if nm not in dd: continue
        img,al=dd[nm]; L=rgba(img,al); bb=L.getbbox()
        if not bb: continue
        c=L.crop(bb); c.thumbnail((tw-16,th-46))
        t=chk.copy().convert('RGBA'); t.alpha_composite(c,((tw-c.width)//2,(th-40-c.height)//2+4))
        t=t.convert('RGB'); ImageDraw.Draw(t).text((10,th-34),KN[nm],font=font(20),fill=(40,30,50))
        tiles.append(t)
    orig=Image.fromarray(a).resize((tw,th))
    tiles=[orig]+tiles
    cols=5; rows=(len(tiles)+cols-1)//cols
    S=Image.new('RGB',(cols*(tw+10)+10,rows*(th+10)+70),(30,24,38))
    ImageDraw.Draw(S).text((14,18),title,font=font(28),fill=(245,235,250))
    for k,t in enumerate(tiles): S.paste(t,(10+(k%cols)*(tw+10),60+(k//cols)*(th+10)))
    S.save(f'{OUT}/layers_{i:02d}.jpg',quality=88)

names=json.load(open('/tmp/scripts/profiles.json'))
for i in map(int,sys.argv[1:]):
    a,res,info=l2d.run(i,OV.get(str(i),{}))
    H,W=a.shape[:2]
    psd=PSDImage.new('RGBA',(W,H))
    ref=PixelLayer.frompil(Image.fromarray(a).convert('RGBA'),psd,'ref')
    ref.name='원본_참고'; ref.visible=False; psd.append(ref)
    for nm,img,al in res:
        L=rgba(img,al); bb=L.getbbox()
        if not bb: continue
        ly=PixelLayer.frompil(L.crop(bb),psd,nm,top=bb[1],left=bb[0]); ly.name=KN[nm]; psd.append(ly)
    psd.save(f'{OUT}/live2d_{i:02d}.psd')
    nm=names[i-1][0] if isinstance(names,list) else str(i)
    breakdown(a,res,i,f'#{i:02d} {nm} - Live2D 레이어 분리 초안')
    head_motion(a,res,info,i)
    print(i,os.path.getsize(f'{OUT}/live2d_{i:02d}.psd')//1024,'KB',flush=True)
