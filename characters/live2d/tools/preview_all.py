import pickle,numpy as np,json,sys,glob
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
MD=json.load(open('/tmp/mouth_det.json')); MD['5']=[482,376,527,383]
EG=json.load(open('/tmp/eye_geo.json'))
fp=[f for f in glob.glob('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/*') if 'retendard' in f]
F=ImageFont.truetype(sorted(fp)[-1],16)
def prev(i,src='/tmp/figparts'):
    P=f'{i:02d}'
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/v4_{P}.pkl','rb'))
    Pp={k.split('/')[-1][3:-4]:Image.open(k) for k in glob.glob(f'{src}/{P}/png/{P}_*.png')}
    x0,y0,x1,y1=MD[str(i)]
    def comp(hide_eyes=False,hide_mouth=False,after={}):
        c=Image.new('RGBA',(1024,1536),(236,236,240,255))
        for nm,img,al,grp in st:
            g=grp or ''
            if nm=='원본_참고' or '#hidden' in g or '입_벌림' in g: continue
            if hide_eyes and g.startswith('눈_'): continue
            if hide_mouth and g.startswith('입'): continue
            im2=img; al2=al
            if hide_mouth and nm=='얼굴':
                im2=img.copy(); m=np.zeros(al.shape,bool); m[y0-3:y1+4,x0-3:x1+4]=True
                # fill with local skin (median around)
                ring=np.zeros_like(m); ring[y0-8:y1+9,x0-8:x1+9]=True; ring&=~m
                im2[m]=np.median(img[ring&(al>200)],0)
            if hide_eyes and nm=='안경':
                al2=al.copy()
            c.alpha_composite(Image.fromarray(np.dstack([im2,al2]),'RGBA'))
            for k in after.get(nm,[]): c.alpha_composite(Pp[k])
        return c.convert('RGB')
    L=EG[str(i)]['L_눈동자'];R=EG[str(i)]['R_눈동자']
    cx=(L[0]+R[2])//2; cy=(L[1]+R[3])//2
    box=(cx-150,cy-130,cx+150,cy+max(130,y1-cy+40))
    eyeL='윗속눈썹'
    faces=[('원본',comp()),
     ('blush+highlight',comp(after={'얼굴':['blush'],'윗속눈썹':['eye_highlight']})),
     ('happy+smile+blush',comp(hide_eyes=True,hide_mouth=True,after={'얼굴':['blush','eye_happy_L','eye_happy_R','mouth_smile']})),
     ('open+highlight',comp(hide_mouth=True,after={'얼굴':['mouth_open'],'윗속눈썹':['eye_highlight']})),
     ('forehead',comp(after={'얼굴':['forehead_shadow']}))]
    tw=300; th=int(tw*(box[3]-box[1])/(box[2]-box[0]))
    S=Image.new('RGB',(tw*5,th+24),(255,255,255)); d=ImageDraw.Draw(S)
    for k,(t,im) in enumerate(faces):
        S.paste(im.crop(box).resize((tw,th),Image.LANCZOS),(k*tw,24)); d.text((k*tw+6,3),f'#{P} {t}',font=F,fill=(20,20,30))
    return S
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[2:]]
    rows=[prev(i) for i in ids]
    Wd=max(r.width for r in rows); Ht=sum(r.height for r in rows)
    S=Image.new('RGB',(Wd,Ht),(255,255,255)); y=0
    for r in rows: S.paste(r,(0,y)); y+=r.height
    S.save(sys.argv[1],quality=88)
