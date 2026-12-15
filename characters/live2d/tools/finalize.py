import json,glob,numpy as np
from PIL import Image,ImageDraw,ImageFont
fp=[f for f in glob.glob('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/*') if 'retendard' in f]
FB=ImageFont.truetype(sorted(fp)[-1],22); FS=ImageFont.truetype(sorted(fp)[0],18)
P=json.load(open('/tmp/scripts/profiles.json'))
OUT='/tmp/l2d/out2'
# layer sheets with title
for i in range(1,16):
    b=Image.open(f'/tmp/l2d/dbg/st_{i:02d}.jpg'); S=Image.new('RGB',(b.width,b.height+60),(30,24,38))
    S.paste(b,(0,60)); ImageDraw.Draw(S).text((16,16),f'#{i:02d} {P[i-1][0]} - Live2D 레이어 (3단계 점검판)',font=FB,fill=(245,240,250))
    S.save(f'{OUT}/layers_{i:02d}.jpg',quality=85)
# all-motion montage 5x3, 200x250 tiles
gifs=[Image.open(f'{OUT}/motion_{i:02d}.gif') for i in range(1,16)]
frames=[]
for f in range(24):
    S=Image.new('RGB',(1000,750),(236,236,240))
    for k,g in enumerate(gifs):
        g.seek(f); S.paste(g.convert('RGB').resize((200,250),Image.LANCZOS),((k%5)*200,(k//5)*250))
    frames.append(S.quantize(colors=255,method=Image.MEDIANCUT,dither=Image.FLOYDSTEINBERG))
frames[0].save(f'{OUT}/all_motion_preview.gif',save_all=True,append_images=frames[1:],duration=80,loop=0)
# before / after at the -6 deg frame for a few characters
old='/mnt/project-files/guest_characters/live2d/preview'
picks=[2,7,9,14]
tiles=[]
for i in picks:
    o=Image.open(f'{old}/motion_{i:02d}.gif'); o.seek(18); o=o.convert('RGB')
    n=Image.open(f'{OUT}/motion_{i:02d}.gif'); n.seek(18); n=n.convert('RGB')
    tiles.append((i,o,n))
w,h=tiles[0][1].size
S=Image.new('RGB',(len(picks)*w*2+ (len(picks)-1)*16, h+44),(250,250,252))
d=ImageDraw.Draw(S)
for k,(i,o,n) in enumerate(tiles):
    x=k*(2*w+16)
    S.paste(o,(x,44)); S.paste(n,(x+w,44))
    d.text((x+8,10),f'#{i:02d} 이전',font=FS,fill=(150,40,40)); d.text((x+w+8,10),f'#{i:02d} 수정 후',font=FS,fill=(30,110,60))
S.save(f'{OUT}/before_after.jpg',quality=88)
print('done')
