import sys,os,pickle,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer, Group
import glob
OUT='/tmp/l2d/out2'
fp=sorted(f for f in glob.glob('/home/user/021027dino-afk/brownbanana/.agents/skills/canvas-design/canvas-fonts/*') if 'retendard' in f)
FB=ImageFont.truetype([f for f in fp if 'Bold' in f][0] if any('Bold' in f for f in fp) else fp[0],26); FS=ImageFont.truetype(fp[0],15)
names=json.load(open('/tmp/scripts/profiles.json'))
def mklayer(parent,img,al,name):
    L=Image.fromarray(np.dstack([img,al]),'RGBA'); bb=L.getbbox()
    if not bb: return None
    ly=PixelLayer.frompil(L.crop(bb),parent,'x',top=bb[1],left=bb[0]); ly.name=name; return ly
def mkgroup(parent,name):
    g=Group.new(parent,'g'); g.name=name; return g
for i in map(int,sys.argv[1:]):
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/st_{i:02d}.pkl','rb'))
    H,W=a.shape[:2]
    psd=PSDImage.new('RGBA',(W,H))
    ref=PixelLayer.frompil(Image.fromarray(a).convert('RGBA'),psd,'ref'); ref.name='원본_참고'; ref.visible=False
    groups={}
    def getgroup(path):
        if path in groups: return groups[path]
        parts=path.split('/'); parent=psd if len(parts)==1 else getgroup('/'.join(parts[:-1]))
        g=mkgroup(parent,parts[-1]); groups[path]=g; return g
    # psd-tools Group.new appends to parent automatically? ensure order: build list then append
    for nm,img,al,grp in st:
        hidden=False; g=None
        if grp:
            if '#hidden' in grp: hidden=True; grp=grp.replace('#hidden','')
            g=getgroup(grp)
        ly=mklayer(g if g is not None else psd,img,al,nm)
        if ly is None: continue
        if hidden: ly.visible=False
        if g is None: psd.append(ly)
        else: g.append(ly)
    if '입/입_벌림' in groups: groups['입/입_벌림'].visible=False
    psd.save(f'{OUT}/live2d_{i:02d}.psd')
    # check structure
    p=PSDImage.open(f'{OUT}/live2d_{i:02d}.psd')
    def walk(l,d=0,acc=None):
        acc=acc if acc is not None else []
        for c in l:
            acc.append('  '*d+c.name+('' if c.visible else ' (숨김)'))
            if c.is_group(): walk(c,d+1,acc)
        return acc
    tree=walk(p)
    open(f'{OUT}/layers_{i:02d}.txt','w').write('\n'.join(tree))
    print(i,os.path.getsize(f'{OUT}/live2d_{i:02d}.psd')//1024,'KB',len(tree),'nodes',flush=True)
