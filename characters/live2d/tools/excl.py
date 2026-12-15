import numpy as np,os,cv2
from PIL import Image
from scipy import ndimage as ndi
W,H=1024,1536
def svg(body,defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
# ---------- 06 monocle ----------
cx,cy,rx,ry=454.4,228.4,32.4,29.9; ROT=-7.2
defs=('<linearGradient id="goldG" x1="425" y1="199" x2="488" y2="259" gradientUnits="userSpaceOnUse">'
      '<stop offset="0" stop-color="#E9D6BE"/><stop offset="0.35" stop-color="#C9A57A"/><stop offset="0.7" stop-color="#9A7650"/><stop offset="1" stop-color="#D8BE98"/></linearGradient>'
      '<linearGradient id="lensG" x1="425" y1="199" x2="488" y2="259" gradientUnits="userSpaceOnUse">'
      '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0.22"/><stop offset="0.5" stop-color="#E8F0FF" stop-opacity="0.06"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0.14"/></linearGradient>')
lens=f'<ellipse id="lens_glass" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#lensG)"/>'
glare=(f'<path id="lens_glare" d="M{cx-22},{cy-12} Q{cx-12},{cy-24} {cx+2},{cy-26} Q{cx-10},{cy-20} {cx-19},{cy-8} Z" fill="#FFFFFF" opacity="0.32"/>'
       f'<path d="M{cx+16},{cy+18} Q{cx+22},{cy+12} {cx+25},{cy+5} Q{cx+24},{cy+13} {cx+18},{cy+20} Z" fill="#FFFFFF" opacity="0.35"/>')
rim=(f'<ellipse id="rim_outer" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#6E5038" stroke-width="3.6"/>'
     f'<ellipse id="rim_gold" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="url(#goldG)" stroke-width="2.2"/>'
     f'<ellipse id="rim_hilite" cx="{cx}" cy="{cy}" rx="{rx-0.4}" ry="{ry-0.4}" fill="none" stroke="#F6EBDC" stroke-width="0.7" stroke-dasharray="18 70" stroke-dashoffset="40" opacity="0.9"/>')
# hinge/loop at the bottom-left where the chain attaches
ang=np.radians(118); hx,hy=cx+rx*np.cos(ang)*1.02,cy+ry*np.sin(ang)*1.02
loop=f'<circle id="chain_loop" cx="{hx:.1f}" cy="{hy+1.5:.1f}" r="2.4" fill="none" stroke="#7C5C41" stroke-width="2.2"/><circle cx="{hx:.1f}" cy="{hy+1.5:.1f}" r="2.4" fill="none" stroke="#D2B48C" stroke-width="1.0"/>'
# chain: alternating links hanging down with a slight sway to (438,283)
links=''; y=hy+5; k=0
pts=[]
while y<284:
    t=(y-hy)/(284-hy); x=hx+(438-hx)*t+0.8*np.sin(t*3.1)
    if k%2==0: links+=f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="1.5" ry="2.4" fill="none" stroke="#7C5C41" stroke-width="1.6"/><ellipse cx="{x:.1f}" cy="{y:.1f}" rx="1.5" ry="2.4" fill="none" stroke="#D9BE96" stroke-width="0.7"/>'
    else: links+=f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="0.9" ry="2.3" fill="#B08E6E" stroke="#7C5C41" stroke-width="0.6"/>'
    y+=3.6; k+=1
# end charm
links+=f'<path d="M438,284 l3.2,4.2 l-3.2,4.6 l-3.2,-4.6 Z" fill="url(#goldG)" stroke="#6E5038" stroke-width="0.9"/>'
os.makedirs('/tmp/figparts/06/svg',exist_ok=True)
open('/tmp/figparts/06/svg/06_monocle.svg','w').write(svg(f'<g id="monocle"><g id="lens_rim" transform="rotate({ROT} {cx} {cy})">{lens}{glare}{rim}</g>{loop}</g><g id="chain">{links}</g>',defs))
# ---------- 12 glow ----------
C='#00E5FF'
def eye_glow(cx,cy,R):
    s=R/15.5
    g=(f'<ellipse cx="{cx}" cy="{cy}" rx="{R*1.25:.1f}" ry="{R*1.32:.1f}" fill="url(#irisG)" />')
    rings=(f'<g filter="url(#gb)" opacity="0.85"><circle cx="{cx}" cy="{cy}" r="{R:.1f}" fill="none" stroke="{C}" stroke-width="{3.2*s:.1f}"/>'
           f'<circle cx="{cx}" cy="{cy}" r="{7*s:.1f}" fill="none" stroke="{C}" stroke-width="{2.6*s:.1f}"/><circle cx="{cx}" cy="{cy}" r="{3.2*s:.1f}" fill="{C}"/></g>'
           f'<g id="core_lines" stroke="#CFFBFF" fill="none" stroke-linecap="round"><circle cx="{cx}" cy="{cy}" r="{R:.1f}" stroke-width="{1.1*s:.1f}" stroke-dasharray="{R*1.25:.1f} {R*0.32:.1f}" stroke-dashoffset="{R*0.16:.1f}"/>'
           f'<circle cx="{cx}" cy="{cy}" r="{7*s:.1f}" stroke-width="{1.0*s:.1f}"/>'
           +''.join(f'<path d="M{cx+dx*(R-3*s):.1f},{cy+dy*(R-3*s):.1f} L{cx+dx*(R+3*s):.1f},{cy+dy*(R+3*s):.1f}" stroke-width="{1.2*s:.1f}"/>' for dx,dy in ((0,-1),(1,0),(0,1),(-1,0)))
           +f'</g><circle cx="{cx}" cy="{cy}" r="{2.0*s:.1f}" fill="#F2FEFF"/>')
    return g.replace('irisG',f'irisG{cx}')+rings, f'<radialGradient id="irisG{cx}" cx="{cx}" cy="{cy}" r="{R*1.32:.1f}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{C}" stop-opacity="0.55"/><stop offset="0.6" stop-color="{C}" stop-opacity="0.22"/><stop offset="1" stop-color="{C}" stop-opacity="0"/></radialGradient>'
eL,dL=eye_glow(447,266.5,15.5); eR,dR=eye_glow(570,266.5,15.5)
bx,by=608,559
bro=(f'<circle cx="{bx}" cy="{by}" r="34" fill="url(#broG)"/>'
     f'<g filter="url(#gb)" opacity="0.9"><circle cx="{bx}" cy="{by}" r="15" fill="none" stroke="{C}" stroke-width="4.5"/><circle cx="{bx}" cy="{by}" r="6.5" fill="{C}"/></g>'
     f'<g stroke="#D6FCFF" fill="none"><circle cx="{bx}" cy="{by}" r="15" stroke-width="1.6"/><circle cx="{bx}" cy="{by}" r="9.5" stroke-width="1.1" opacity="0.8"/></g><circle cx="{bx}" cy="{by}" r="3.4" fill="#F2FEFF"/>')
defs=(dL+dR+f'<radialGradient id="broG" cx="{bx}" cy="{by}" r="34" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{C}" stop-opacity="0.6"/><stop offset="0.5" stop-color="{C}" stop-opacity="0.25"/><stop offset="1" stop-color="{C}" stop-opacity="0"/></radialGradient>'
      '<filter id="gb" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>')
os.makedirs('/tmp/figparts/12/svg',exist_ok=True)
open('/tmp/figparts/12/svg/12_glow.svg','w').write(svg(f'<g id="iris_glow_L">{eL}</g><g id="iris_glow_R">{eR}</g><g id="brooch_glow">{bro}</g>',defs))
# ---------- 08 mask (raster extraction) ----------
import pickle
a,info,st=pickle.load(open('/tmp/l2d/cache/v4_08.pkl','rb'))
b=np.array(Image.open('/mnt/project-files/guest_characters/live2d/base/base_08.png').convert('RGB')).astype(int)
A=np.zeros((H,W),np.uint8)
for nm,img,al,g in st:
    if nm!='원본_참고' and '#hidden' not in (g or ''): A=np.maximum(A,al)
R_,G_,B_=b[...,0],b[...,1],b[...,2]; lum=b.mean(2)
hair=(B_>G_+14)&(R_>G_+4)
skin=(np.arange(H)[:,None]>235)&(R_>G_+12)&(G_>B_-6)&(R_-B_<70)&(lum>165)&(R_<252)&~((R_>200)&(G_<120))
reg=np.zeros((H,W),bool); reg[0:250,552:716]=True; reg[232:352,622:702]=True
m=reg&(A>40)&~hair&~skin
m=ndi.binary_opening(m,iterations=1)
lb,n=ndi.label(m); sz=ndi.sum(m,lb,range(1,n+1))
keep=np.zeros_like(m)
for k in range(1,n+1):
    if sz[k-1]>=60: keep|=lb==k
keep=ndi.binary_closing(keep,iterations=2)&reg
hh=ndi.binary_fill_holes(keep)&~keep; hl,hn=ndi.label(hh)
for k in range(1,hn+1):
    if (hl==k).sum()<25: keep|=hl==k
lb,n=ndi.label(keep); sz=ndi.sum(keep,lb,range(1,n+1)); big=np.argmax(sz)+1; k2=lb==big
for k in range(1,n+1):
    ys,xs=np.where(lb==k)
    if k!=big and sz[k-1]>250 and xs.mean()>600: k2|=lb==k
keep=k2
alpha=(cv2.GaussianBlur(keep.astype(np.float32),(0,0),0.7)*255).clip(0,255).astype(np.uint8)
alpha=np.minimum(alpha,A)
out=np.dstack([b.astype(np.uint8),alpha])
os.makedirs('/tmp/figparts/08/png',exist_ok=True)
Image.fromarray(out,'RGBA').save('/tmp/figparts/08/png/08_mask.png')
np.save('/tmp/figparts/08/mask_keep.npy',keep)
print('mask px',keep.sum())
