import pickle,numpy as np,json
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
g=json.load(open('/tmp/geo_bbox.json'))
res={}
tiles=[]
for i in range(1,16):
    base=np.array(Image.open(f'/mnt/project-files/guest_characters/live2d/base/base_{i:02d}.png').convert('RGB')).astype(int)
    d=g[str(i)]
    L=d['눈_L/눈동자'];R=d['눈_R/눈동자']
    lcx=(L[0]+L[2])/2; rcx=(R[0]+R[2])/2; ecy=(L[1]+L[3]+R[1]+R[3])/4; sp=rcx-lcx; cx=(lcx+rcx)/2
    y0=int(ecy+0.45*sp); y1=int(ecy+1.0*sp); x0=int(cx-0.34*sp); x1=int(cx+0.34*sp)
    reg=base[y0:y1,x0:x1]; lum=reg.mean(2)
    bg=np.median(lum)
    m=(lum<bg-30)
    cnt=m.sum(1)
    rows=np.where(cnt>=max(6,0.09*sp))[0]
    if len(rows)==0: res[i]=None; continue
    r0=rows[0]
    band=np.zeros_like(m); band[max(0,r0-8):r0+10]=m[max(0,r0-8):r0+10]
    # keep components that touch rows r0..r0+3
    lb,n=ndi.label(band,structure=np.ones((3,3)))
    keep=set(lb[r0:r0+3][band[r0:r0+3]].ravel())
    # also include components horizontally near (same band) with small vertical extent
    mm=np.isin(lb,list(keep))
    for k in range(1,n+1):
        ys,xs=np.where(lb==k)
        if k not in keep and len(xs)>=5 and ys.max()-ys.min()<=8 and abs(ys.mean()-r0)<7: mm|=lb==k
    ys,xs=np.where(mm)
    res[i]=[int(xs.min()+x0),int(ys.min()+y0),int(xs.max()+x0),int(ys.max()+y0)]
    im=Image.fromarray(base[y0-10:y1+10,x0-10:x1+10].astype(np.uint8)).resize(((x1-x0+20)*3,(y1-y0+20)*3))
    dr=ImageDraw.Draw(im); b=res[i]
    dr.rectangle([(b[0]-x0+10)*3,(b[1]-y0+10)*3,(b[2]-x0+10)*3,(b[3]-y0+10)*3],outline=(255,0,0))
    dr.text((3,3),f'#{i:02d} {res[i]}',fill=(255,0,0))
    tiles.append(im.resize((300,int(300*im.height/im.width))))
print(res)
json.dump(res,open('/tmp/mouth_det.json','w'))
hh=max(t.height for t in tiles)
S=Image.new('RGB',(300*5,hh*3),(255,255,255))
for k,t in enumerate(tiles): S.paste(t,((k%5)*300,(k//5)*hh))
S.save('/tmp/mouth_det.jpg',quality=85)
