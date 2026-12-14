import numpy as np
from scipy import ndimage as ndi
def runs(row,minlen=5):
    d=np.diff(np.concatenate([[0],row.astype(np.int8),[0]]))
    s=np.where(d==1)[0]; e=np.where(d==-1)[0]-1
    return [(a,b) for a,b in zip(s,e) if b-a+1>=minlen]
def arm_masks(a,res,info):
    H,W=a.shape[:2]; x,y,w,h=info['box']
    A=info['alpha']>127
    L={nm:al>127 for nm,img,al in res}
    cx=x+w/2; chin=info['chin']
    rs=int(chin+0.30*h)
    out={}
    for side in ('L','R'):
        widths=[]; rows={}
        prev=None
        for r in range(rs,H):
            rr=runs(L['body'][r],8)
            if not rr: break
            q=rr[0] if side=='L' else rr[-1]
            edge=q[0] if side=='L' else q[1]
            if prev is not None and r>rs+1.2*h:
                if (side=='L' and edge>prev+0.12*w) or (side=='R' and edge<prev-0.12*w): break
            prev=edge if prev is None else (0.7*prev+0.3*edge)
            gap = len(rr)>=2 and ((side=='L' and q[1]<cx-0.28*w) or (side=='R' and q[0]>cx+0.28*w))
            if gap and r>rs+0.6*h: widths.append(q[1]-q[0]+1)
            rows[r]=(q,gap)
        if not rows: continue
        aw=int(np.median(widths)) if len(widths)>5 else int(0.30*w)
        aw=int(min(max(aw,0.2*w),0.45*w))
        m=np.zeros((H,W),bool)
        for r,(q,gap) in rows.items():
            if gap and r>rs+0.6*h and (q[1]-q[0]+1)<1.4*aw: m[r,q[0]:q[1]+1]=True
            else:
                if side=='L': m[r,q[0]:q[0]+aw]=True
                else: m[r,q[1]-aw+1:q[1]+1]=True
        m&=A&L['body']
        m=ndi.binary_opening(m,iterations=2)
        lab,n=ndi.label(m)
        if n:
            sz=ndi.sum(m,lab,range(1,n+1)); m=lab==(1+int(np.argmax(sz)))
        out[side]=m
    return out

import json, cv2
POLY=json.load(open('/tmp/scripts/arm_polys.json'))
def arms_final(i,a,res,info):
    H,W=a.shape[:2]
    L={nm:al>127 for nm,img,al in res}
    if str(i) in POLY:
        p=POLY[str(i)]; out={}
        for side in ('L','R'):
            pts=np.array(p['L'],np.int32)
            if side=='R': pts=np.stack([2*p['cx']-pts[:,0],pts[:,1]],1)
            m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[pts],1)
            out[side]=(m>0)&L['body']
        return out
    return arm_masks(a,res,info)
