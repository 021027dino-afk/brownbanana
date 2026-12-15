import sys; sys.path.insert(0,'/tmp/scripts')
from motion2 import render
from PIL import Image
import pickle
for i in map(int,sys.argv[1:]):
    fr=render(i,size=520,only=[0,6,18],save=False)  # rest, +6deg, -6deg
    W=sum(f.width for f in fr); S=Image.new('RGB',(W,fr[0].height))
    x=0
    for f in fr: S.paste(f,(x,0)); x+=f.width
    S.save(f'/tmp/l2d/dbg/audit_{i:02d}.jpg',quality=90)
    print(i,flush=True)
