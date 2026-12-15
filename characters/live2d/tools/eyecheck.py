import pickle,numpy as np,json
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
g=json.load(open('/tmp/geo_bbox.json'))
tiles=[];geo={}
for i in range(1,16):
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/v4_{i:02d}.pkl','rb'))
    base=Image.open(f'/mnt/project-files/guest_characters/live2d/base/base_{i:02d}.png').convert('RGB')
    E={}
    for nm,img,al,gr in st:
        gr=gr or ''
        if gr.startswith('눈_'):
            side=gr[2]
            m=al>100
            if not m.any(): continue
            if nm=='눈동자':
                lb,n=ndi.label(m); sz=ndi.sum(m,lb,range(1,n+1)); m=lb==(np.argmax(sz)+1)
            ys,xs=np.where(m); E[(side,nm)]=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]
    geo[i]={f'{k[0]}_{k[1]}':v for k,v in E.items()}
    cx=(E[('L','눈동자')][0]+E[('R','눈동자')][2])//2; cy=E[('L','눈동자')][1]
    box=(cx-130,cy-50,cx+130,cy+50)
    t=base.crop(box).resize((780,300)); dr=ImageDraw.Draw(t)
    for (s,nm),b in E.items():
        col={'눈동자':(255,0,0),'감은눈':(0,160,255),'윗속눈썹':(0,200,0)}.get(nm)
        if col: dr.rectangle([(b[0]-box[0])*3,(b[1]-box[1])*3,(b[2]-box[0])*3,(b[3]-box[1])*3],outline=col,width=2)
    dr.text((4,4),f'#{i:02d}',fill=(255,0,0)); tiles.append(t)
json.dump(geo,open('/tmp/eye_geo.json','w'),ensure_ascii=False)
S=Image.new('RGB',(780*3,300*5))
for k,t in enumerate(tiles): S.paste(t,((k%3)*780,(k//3)*300))
S.resize((1560,1000)).save('/tmp/eye_check.jpg',quality=85)
