import pickle,json,numpy as np,cv2
from PIL import Image
from scipy import ndimage as ndi
W,H=1024,1536
base=np.array(Image.open('/mnt/project-files/guest_characters/live2d/base/base_01.png').convert('RGB'))
a,info,st=pickle.load(open('/tmp/l2d/cache/st_01.pkl','rb'))
L={nm:al for nm,img,al,g in st}
SKIN='#F4E0D7'; SKIN_SH='#E3BFB3'; SKIN_SH2='#CFA092'; LINE_SK='#8C5A52'; LASH='#201818'; LIPLINE='#9E6563'
def svg(body,defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
def pth(pts,close=True):
    s='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in pts); return s+(' Z' if close else '')
def smooth_path(cnt):
    # closed Catmull-Rom -> cubic beziers
    P=np.asarray(cnt,float); n=len(P); d=f'M{P[0][0]:.1f},{P[0][1]:.1f}'
    for i in range(n):
        p0,p1,p2,p3=P[i-1],P[i],P[(i+1)%n],P[(i+2)%n]
        c1=p1+(p2-p0)/6; c2=p2-(p3-p1)/6
        d+=f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d+' Z'
def contour_path(mask,eps=0.9,minarea=20):
    cs,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    out=[]
    for c in cs:
        if cv2.contourArea(c)<minarea: continue
        c=cv2.approxPolyDP(c,eps,True)[:,0,:]
        out.append(smooth_path(c))
    return ' '.join(out)
def tapered(p0,c,p2,wmax,n=24,ends=0.25):
    # filled stroke along a quadratic bezier with width tapering to the ends
    t=np.linspace(0,1,n); P0,C,P2=map(np.array,(p0,c,p2))
    B=((1-t)**2)[:,None]*P0+(2*(1-t)*t)[:,None]*C+(t**2)[:,None]*P2
    D=(2*(1-t))[:,None]*(C-P0)+(2*t)[:,None]*(P2-C); N=np.stack([-D[:,1],D[:,0]],1); N/=np.linalg.norm(N,axis=1)[:,None]
    w=(ends+(1-ends)*np.sin(np.pi*t))*wmax/2
    up=B+N*w[:,None]; dn=B-N*w[:,None]
    return pth(np.vstack([up,dn[::-1]]))
layers={}
# ---------- blush ----------
defs=''.join(f'<radialGradient id="blushG{k}" cx="{cx}" cy="{cy}" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({cx} {cy}) scale({rx} {ry}) translate({-cx} {-cy})"><stop offset="0" stop-color="#F39A9A" stop-opacity="0.62"/><stop offset="0.55" stop-color="#F5A8A4" stop-opacity="0.32"/><stop offset="1" stop-color="#F7B4AE" stop-opacity="0"/></radialGradient>' for k,(cx,cy,rx,ry) in enumerate([(436,288,26,12),(574,282,24,11)]))
hat=''
for cx,cy in ((436,288),(574,282)):
    for dx in (-9,-2,5):
        hat+=f'<path d="M{cx+dx-2.5},{cy+3.5} L{cx+dx+2.5},{cy-3.5}" stroke="#E0707A" stroke-width="1.3" stroke-linecap="round"/>'
layers['01_blush']=svg(f'<g id="blush_soft"><ellipse cx="436" cy="288" rx="26" ry="12" fill="url(#blushG0)"/><ellipse cx="574" cy="282" rx="24" ry="11" fill="url(#blushG1)"/></g><g id="blush_hatch" opacity="0.45">{hat}</g>',defs)
# ---------- eye highlight ----------
def star(cx,cy,r):
    k=r*0.28; pts=[(cx,cy-r),(cx+k,cy-k),(cx+r,cy),(cx+k,cy+k),(cx,cy+r),(cx-k,cy+k),(cx-r,cy),(cx-k,cy-k)]
    return pth(pts)
hl=''
for side,(bx,by,sx,sy,tx,ty) in (('L',(437,237,449,249,452,232)),('R',(551,231,564,243,566,226))):
    hl+=f'<g id="hl_{side}"><circle id="glow_{side}" cx="{bx}" cy="{by}" r="5.5" fill="#FFFFFF" opacity="0.45"/><circle cx="{bx}" cy="{by}" r="3.1" fill="#FFFFFF"/><circle cx="{sx}" cy="{sy}" r="1.6" fill="#FFFFFF" opacity="0.9"/><path d="{star(tx,ty,4.2)}" fill="#FFFFFF" opacity="0.95"/></g>'
layers['01_eye_highlight']=svg(hl)
# ---------- forehead shadow ----------
# wide soft panel under the front hair: X 380-640, Y 120-245, #0D0B1A 70% -> 0%, edges faded by blur
FH=dict(x0=380,y0=120,x1=640,y1=245,blur=8)
defs=('<linearGradient id="fhG" x1="0" y1="120" x2="0" y2="245" gradientUnits="userSpaceOnUse">'
      '<stop offset="0" stop-color="#0D0B1A" stop-opacity="0.7"/><stop offset="0.55" stop-color="#0D0B1A" stop-opacity="0.38"/>'
      '<stop offset="1" stop-color="#0D0B1A" stop-opacity="0"/></linearGradient>'
      '<filter id="fhB" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>')
fx0,fy0,fx1,fy1=FH['x0']+10,FH['y0']+8,FH['x1']-10,FH['y1']-6
layers['01_forehead_shadow']=svg(f'<rect id="forehead_shadow_panel" x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" rx="44" ry="40" fill="url(#fhG)" filter="url(#fhB)"/>',defs)
# ---------- happy eyes ----------
def happy(p0,apex,p2,thick,flick):
    cy_up=(4*apex[1]-p0[1]-p2[1])/2; cx=(4*apex[0]-p0[0]-p2[0])/2
    body=tapered(p0,(cx,cy_up),p2,thick,n=30,ends=0.12)
    f0,f1=flick; fl=tapered(f0,((f0[0]+f1[0])/2,(f0[1]+f1[1])/2-1),f1,2.2,n=10,ends=0.1)
    return f'<path d="{body}" fill="{LASH}"/><path d="{fl}" fill="{LASH}"/>'
layers['01_eye_happy_L']=svg(happy((407,242),(443,229),(479,240),3.6,((410,239.5),(400,245))))
layers['01_eye_happy_R']=svg(happy((527,236),(562,223.5),(598,233),3.6,((595,232),(606,236.5))))
# ---------- mouth smile ----------
sm=tapered((481,320.5),(501,329),(521,319.5),2.0,n=26,ends=0.2)
layers['01_mouth_smile']=svg(f'<ellipse cx="501" cy="328.5" rx="9" ry="2.4" fill="#F2B4AC" opacity="0.55"/><path d="{sm}" fill="{LIPLINE}"/>')
# ---------- mouth open ----------
top='M483,321 Q501,323.5 519,320.5'
shape=top+' C517,332 509,338.5 501,338.5 C493,338.5 485,332 483,321 Z'
defs='<linearGradient id="moG" x1="0" y1="321" x2="0" y2="338.5" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5A1A2A"/><stop offset="1" stop-color="#B4485C"/></linearGradient>'
teeth='M485.5,321.8 Q501,324.3 516.8,321.3 L516,324.6 Q501,327.6 486.3,325 Z'
tongue='M492,337.6 C493,331.5 509,331.5 510,337.4 C506,338.6 496,338.7 492,337.6 Z'
upper=tapered((482.5,321.2),(501,323.6),(519.5,320.4),2.4,n=24,ends=0.35)
lower='M483.2,322 C485,332 493,338.6 501,338.6 C509,338.6 517,332 518.8,321'
layers['01_mouth_open']=svg(f'<g id="mouth_open"><path id="mouth_inside" d="{shape}" fill="url(#moG)"/><path id="tongue" d="{tongue}" fill="#E27C88"/><path id="teeth_upper" d="{teeth}" fill="#F7F0E6"/><path id="lip_upper_line" d="{upper}" fill="#8E4A4E"/><path id="lip_lower_line" d="{lower}" fill="none" stroke="#8E4A4E" stroke-width="1.5" stroke-linecap="round"/></g>',defs)
# ---------- bare hands ----------
A=info['alpha']>127
lum=base.mean(2)
CUT={'L':[(40,1211),(90,1212),(119,1226),(123,1236),(150,1236)],'R':[(840,1236),(880,1236),(886,1226),(925,1212),(980,1211)]}
def hand(side):
    if side=='L': box=(30,140,1200,1452); seed=(95,1300); sl=((60,1209),(140,1219))
    else: box=(850,965,1200,1452); seed=(915,1300); sl=((855,1219),(935,1211))
    x0,x1,y0,y1=box
    fg=np.zeros_like(A); fg[y0:y1,x0:x1]=A[y0:y1,x0:x1]&(lum[y0:y1,x0:x1]<150)
    yy,xx=np.mgrid[0:H,0:W]
    (ax,ay),(bx,by)=sl; lineY=ay+(xx-ax)*(by-ay)/(bx-ax)
    fg&=yy>lineY
    lb,_=ndi.label(fg); m=lb==lb[seed[1],seed[0]]
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=2))
    m=ndi.binary_opening(m,iterations=1)
    # sleeve cuff bottom line traced on GUIDE_base: everything above it is sleeve
    cut=np.array(CUT[side],float)
    cy=np.interp(xx[0],cut[:,0],cut[:,1])
    m&=yy>=cy[None,:]
    return m
hands={}
for side in ('L','R'):
    m=hand(side)
    ms=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.3)>0.5
    cut=np.array(CUT[side],float); cyl=np.interp(np.arange(W),cut[:,0],cut[:,1])
    ms&=np.arange(H)[:,None]>=cyl[None,:]
    hands[side]=ms
    body=contour_path(ms,eps=1.0,minarea=200)
    cs_,_=cv2.findContours(ms.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cc=max(cs_,key=cv2.contourArea)
    cc=cv2.approxPolyDP(cc,1.0,True)[:,0,:].astype(float)
    oncut=np.array([abs(p[1]-cyl[int(round(p[0]))])<2.2 for p in cc])
    # rotate so the open run starts right after the cut
    k0=int(np.argmax(oncut)); 
    while oncut[k0%len(cc)]: k0+=1
    order=[(k0+i)%len(cc) for i in range(len(cc))]
    run=[cc[i] for i in order if not oncut[i]]
    P=np.asarray(run,float); outline=f'M{P[0][0]:.1f},{P[0][1]:.1f}'
    for i in range(len(P)-1):
        p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]
        c1=p1+(p2-p0)/6; c2=p2-(p3-p1)/6
        outline+=f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    bh=cv2.morphologyEx(lum.astype(np.float32),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))-lum
    lines=(bh>10)&ndi.binary_erosion(m,iterations=3)
    top=np.where(m.any(1))[0].min(); lines[:top+30]=False
    from skimage.morphology import skeletonize
    sk=skeletonize(lines)
    lb,n=ndi.label(lines,structure=np.ones((3,3)))
    paths=[]
    for k in range(1,n+1):
        comp=lb==k; skc=sk&comp; ls=int(skc.sum())
        if ls<12 or comp.sum()/max(ls,1)>3.5: continue
        cs_,_=cv2.findContours(skc.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        c=max(cs_,key=len)[:,0,:].astype(float)
        # the contour of a 1px line walks out and back: keep the first half (up to the farthest point)
        dd=np.hypot(*(c-c[0]).T); j=int(np.argmax(dd)); c=c[:j+1]
        c=cv2.approxPolyDP(c.astype(np.float32).reshape(-1,1,2),0.8,False)[:,0,:]
        if len(c)<2: continue
        P=np.asarray(c,float); dstr=f'M{P[0][0]:.1f},{P[0][1]:.1f}'
        for i in range(len(P)-1):
            p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]
            c1=p1+(p2-p0)/6; c2=p2-(p3-p1)/6
            dstr+=f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
        paths.append(dstr)
    crease=' '.join(paths)
    shp=''
    # fingertips: lowest contour points of each finger
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=cv2.contourArea)[:,0,:]
    tips=[]; n=len(c)
    for i in range(n):
        y=c[i][1]
        if y<1350: continue
        win=[c[(i+k)%n][1] for k in range(-9,10)]
        if y==max(win) and all(abs(t[0]-c[i][0])>7 for t in tips): tips.append((int(c[i][0]),int(y),i))
    nails=''
    for x,y,i in tips:
        p=c[(i-8)%n]; q=c[(i+8)%n]; mid=((p[0]+q[0])/2,(p[1]+q[1])/2)
        vx,vy=x-mid[0],y-mid[1]; ln=max(1e-3,np.hypot(vx,vy)); vx,vy=vx/ln,vy/ln
        ncx,ncy=x-vx*4.5,y-vy*4.5; ang=np.degrees(np.arctan2(vy,vx))-90
        nails+=f'<g transform="translate({ncx:.1f} {ncy:.1f}) rotate({ang:.1f})"><ellipse rx="2.6" ry="3.6" fill="#7A2A35"/><ellipse cx="-0.8" cy="-1" rx="0.8" ry="1.3" fill="#FFFFFF" opacity="0.55"/></g>'
    xs_=np.where(m.any(0))[0]; lx,rx=(xs_.min(),xs_.max()) if side=='L' else (xs_.max(),xs_.min())
    defs=(f'<linearGradient id="hg{side}" x1="{lx}" y1="0" x2="{rx}" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#F6E6DE"/><stop offset="0.55" stop-color="{SKIN}"/><stop offset="1" stop-color="{SKIN_SH}"/></linearGradient>'
          f'<linearGradient id="hs{side}" x1="0" y1="1208" x2="0" y2="1250" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{SKIN_SH2}" stop-opacity="0.7"/><stop offset="1" stop-color="{SKIN_SH2}" stop-opacity="0"/></linearGradient>')
    layers[f'01_hand_bare_{side}']=svg(f'<path id="hand_fill" d="{body}" fill="url(#hg{side})"/><path id="sleeve_shadow" d="{body}" fill="url(#hs{side})"/><path id="hand_outline" d="{outline}" fill="none" stroke="{LINE_SK}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/><path id="finger_lines" d="{crease}" fill="none" stroke="{LINE_SK}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.8"/><g id="nails">{nails}</g>',defs)
    print(side,'tips',[(t[0],t[1]) for t in tips],'area',int(m.sum()))
for k,v in layers.items():
    open(f'/tmp/fig01/{k}.svg','w').write(v); print(k,len(v))
json.dump(list(layers),open('/tmp/fig01/order.json','w'))

np.save('/tmp/fig01/glove_L.npy',hand('L')); np.save('/tmp/fig01/glove_R.npy',hand('R'))
