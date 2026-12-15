import pickle,numpy as np
from PIL import Image,ImageDraw,ImageFont
import glob
a,info,st=pickle.load(open('/tmp/l2d/cache/v4_01.pkl','rb'))
P={k.split('/')[-1][:-4]:Image.open(k) for k in glob.glob('/tmp/fig01/png/*.png')}
fp=[f for f in glob.glob('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/*') if 'retendard' in f]
F=ImageFont.truetype(sorted(fp)[-1],20)
GL=np.load('/tmp/fig01/glove_L.npy')|np.load('/tmp/fig01/glove_R.npy')
EYE=np.zeros((1536,1024),bool)
for nm,img,al,grp in st:
    if (grp or '').startswith('눈_'): EYE|=al>40
def comp(hide_eyes=False,hide_mouth=False,after={},before={},bg=(236,236,240),noglove=False):
    c=Image.new('RGBA',(1024,1536),bg+(255,))
    for nm,img,al,grp in st:
        g=grp or ''
        if nm=='원본_참고' or '#hidden' in g or '입_벌림' in g: continue
        if hide_eyes and g.startswith('눈_'): continue
        if hide_mouth and g.startswith('입'): continue
        for k in before.get(nm,[]): c.alpha_composite(P[k])
        al2=al.copy()
        if noglove and nm.startswith('팔_'): al2[GL]=0
        if hide_eyes and nm=='안경': al2[EYE]=0
        c.alpha_composite(Image.fromarray(np.dstack([img,al2]),'RGBA'))
        for k in after.get(nm,[]): c.alpha_composite(P[k])
    return c.convert('RGB')
faces=[('원본',comp()),
 ('blush + eye_highlight',comp(after={'얼굴':['01_blush'],'윗속눈썹':['01_eye_highlight']})),
 ('eye_happy + mouth_smile + blush',comp(hide_eyes=True,hide_mouth=True,after={'얼굴':['01_blush','01_eye_happy_L','01_eye_happy_R','01_mouth_smile']})),
 ('mouth_open + highlight',comp(hide_mouth=True,after={'얼굴':['01_mouth_open'],'윗속눈썹':['01_eye_highlight']})),
 ('forehead_shadow',comp(after={'눈썹_R':['01_forehead_shadow']}))]
box=(360,130,660,370)
tw=420; th=int(tw*(box[3]-box[1])/(box[2]-box[0]))
S=Image.new('RGB',(tw*len(faces),th+34),(255,255,255)); d=ImageDraw.Draw(S)
for k,(t,im) in enumerate(faces):
    S.paste(im.crop(box).resize((tw,th),Image.LANCZOS),(k*tw,34)); d.text((k*tw+8,6),t,font=F,fill=(20,20,30))
S.save('/tmp/fig01/preview_faces.jpg',quality=90)
# hands
hb=comp(before={'팔_L':['01_hand_bare_L'],'팔_R':['01_hand_bare_R']},noglove=True)
og=comp()
H=Image.new('RGB',(4*260,330+34),(255,255,255)); d=ImageDraw.Draw(H)
for k,(t,im,bx) in enumerate([('장갑 원본 L',og,(20,1170,150,1452)),('맨손 L',hb,(20,1170,150,1452)),('장갑 원본 R',og,(830,1170,960,1452)),('맨손 R',hb,(830,1170,960,1452))]):
    H.paste(im.crop(bx).resize((260*130//130 if False else 116*2, 282*2//2*1 if False else 330)).resize((232,330)),(k*260+14,34)); d.text((k*260+8,6),t,font=F,fill=(20,20,30))
H.save('/tmp/fig01/preview_hands.jpg',quality=90)
