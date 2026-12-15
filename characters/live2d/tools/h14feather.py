import pickle,numpy as np
from PIL import Image
a,info,st=pickle.load(open('/tmp/l2d/cache/v4_14.pkl','rb'))
lay={n:(np.asarray(i),np.asarray(al)) for n,i,al,g in st}
base=np.asarray(Image.open('/mnt/project-files/guest_characters/live2d/base/base_14.png').convert('RGB'))
CUT={'L':[(100,1160),(123,1161),(150,1165),(182,1171),(200,1174)],'R':[(815,1175),(832,1172),(860,1167),(890,1162),(910,1160)]}
B=20
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
for side,arm in (('L','팔_L'),('R','팔_R')):
    raw=np.array(Image.open(f'/tmp/h14raw/14_hand_bare_{side}.png').convert('RGBA'))
    armal=lay[arm][1]
    cx,cy=zip(*CUT[side])
    out=raw.copy(); A=raw[...,3]
    for x in np.nonzero(A.max(0)>200)[0]:
        c=float(np.interp(x,cx,cy))
        ys=np.nonzero(A[:,x]>200)[0]; e=int(ys.min())
        T=e if e<=c+5 else int(round(c))
        if armal[T-1,x]==0: continue
        # solidify hand's antialiased top rows so the glove-rim highlight under it can't leak
        for y in range(T-2,e):
            if out[y,x,3]>0 and y>=T-2: pass
        good=None
        for y in range(T-B,T):
            if armal[y,x]==0: continue
            p=base[y,x].astype(float)
            if y>=T-9:
                ref=base[T-10,x].astype(float); hc=raw[e+1,x,:3].astype(float) if A[e+1,x]==255 else ref
                k=(y-(T-10))/10.0
                base_px=ref*(1-k)+hc*k if armal[T-10,x]>0 and abs(ref.mean()-hc.mean())<40 else (ref if armal[T-10,x]>0 else p)
            else:
                base_px=p
            w=ss((y-(T-B)+0.5)/B)*(armal[y,x]/255.0)
            ha=out[y,x,3]/255.0
            src=base_px
            na=w+ha*(1-w)
            col=(src*w+out[y,x,:3]*ha*(1-w))/max(na,1e-6)
            out[y,x,:3]=np.clip(col,0,255); out[y,x,3]=int(round(na*255))
        # rows from T to e (partial hand edge): fully opaque, hand colour
        for y in range(T,e+1):
            if A[y,x]>0 or y<e:
                out[y,x,:3]=raw[e+1,x,:3] if A[e+1,x]==255 else out[y,x,:3]; out[y,x,3]=255
    Image.fromarray(out,'RGBA').save(f'/tmp/h14v3/14_hand_bare_{side}.png')
    ys,xs=np.nonzero(out[...,3]); print(side,xs.min(),xs.max(),ys.min(),ys.max())
