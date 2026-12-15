import sys,pickle,numpy as np
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/'+__import__('os').listdir('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/')[0],14) if False else None
import glob
fp=[f for f in glob.glob('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/*') if 'retendard' in f]
F=ImageFont.truetype(sorted(fp)[0],16)
def chk(w,h):
    c=Image.new('RGBA',(w,h),(255,255,255,255)); d=ImageDraw.Draw(c)
    for y in range(0,h,12):
        for x in range(0,w,12):
            if (x//12+y//12)%2: d.rectangle([x,y,x+11,y+11],fill=(222,222,230,255))
    return c
for i in map(int,sys.argv[1:]):
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/st_{i:02d}.pkl','rb'))
    x,y,w,h=info['box']
    tiles=[]
    for nm,img,al,grp in st:
        L=Image.fromarray(np.dstack([img,al]),'RGBA')
        if grp and grp.startswith('눈_L'): box=(x+int(0.08*w),y+int(0.28*h),x+int(0.5*w),y+int(0.6*h))
        elif grp and grp.startswith('눈_R'): box=(x+int(0.5*w),y+int(0.28*h),x+int(0.92*w),y+int(0.6*h))
        elif grp and grp.startswith('입'): box=(x+int(0.35*w),y+int(0.6*h),x+int(0.65*w),y+int(0.85*h))
        elif nm in ('안경','얼굴','눈썹_L','눈썹_R'): box=(x-40,y-40,x+w+40,y+h+40)
        else: box=(0,0,a.shape[1],a.shape[0])
        c=L.crop(box); c=c.resize((220,int(220*c.height/c.width))) if c.width<220 else c; c.thumbnail((220,220))
        t=chk(230,250); t.alpha_composite(c,((230-c.width)//2,5))
        ImageDraw.Draw(t).text((6,228),f'{grp or ""} {nm}'.strip(),font=F,fill=(30,20,40))
        tiles.append(t.convert('RGB'))
    cols=8; rows=(len(tiles)+cols-1)//cols
    S=Image.new('RGB',(cols*232,rows*252),(30,24,38))
    for k,t in enumerate(tiles): S.paste(t,((k%cols)*232,(k//cols)*252))
    S.save(f'/tmp/l2d/dbg/st_{i:02d}.jpg',quality=85)
