import pickle,json,numpy as np,os,sys
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0,'/tmp/scripts')
W,H=1024,1536
EG=json.load(open('/tmp/eye_geo.json'))
MD=json.load(open('/tmp/mouth_det.json'))
MD['5']=[482,376,527,383]
def svg(body,defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
def pth(pts,close=True):
    s='M'+' L'.join(f'{x:.2f},{y:.2f}' for x,y in pts); return s+(' Z' if close else '')
def tapered(p0,c,p2,wmax,n=24,ends=0.25):
    t=np.linspace(0,1,n); P0,C,P2=map(np.array,(p0,c,p2))
    B=((1-t)**2)[:,None]*P0+(2*(1-t)*t)[:,None]*C+(t**2)[:,None]*P2
    D=(2*(1-t))[:,None]*(C-P0)+(2*t)[:,None]*(P2-C); N=np.stack([-D[:,1],D[:,0]],1); N/=np.linalg.norm(N,axis=1)[:,None]
    w=(ends+(1-ends)*np.sin(np.pi*t))*wmax/2
    return pth(np.vstack([B+N*w[:,None],(B-N*w[:,None])[::-1]]))
def hexc(c): c=np.clip(np.round(c),0,255).astype(int); return '#%02X%02X%02X'%tuple(c)
def star(cx,cy,r):
    k=r*0.28; return pth([(cx,cy-r),(cx+k,cy-k),(cx+r,cy),(cx+k,cy+k),(cx,cy+r),(cx-k,cy+k),(cx-r,cy),(cx-k,cy-k)])
OV=json.load(open('/tmp/scripts/overrides.json')) if os.path.exists('/tmp/scripts/overrides.json') else {}
PAL={}
def make(i):
    P=f'{i:02d}'; ov=OV.get(P,{})
    a,info,st=pickle.load(open(f'/tmp/l2d/cache/v4_{P}.pkl','rb'))
    base=np.array(Image.open(f'/mnt/project-files/guest_characters/live2d/base/base_{P}.png').convert('RGB')).astype(float)
    lum=base.mean(2)
    Ly={nm if not (g or '').startswith('눈_') else (g[:3]+nm):(img,al) for nm,img,al,g in st}
    e=EG[str(i)]
    def iris(s):
        x0,y0,x1,y1=e[f'{s}_눈동자']; return (x0+x1)/2,(y0+y1)/2,(x1-x0)/2,(y1-y0)/2
    IL,IR=iris('L'),iris('R'); sp=IR[0]-IL[0]; s=sp/117; ecy=(IL[1]+IR[1])/2; emx=(IL[0]+IR[0])/2
    # palette
    fimg,fal=Ly['얼굴']; fm=fal>200; px=base[fm]; pl=px.mean(1); sk=np.median(px[pl>np.percentile(pl,45)],0)
    skin=sk; skin_sh=sk*[.93,.853,.833]; skin_sh2=sk*[.849,.714,.679]; line_sk=sk*[.574,.402,.381]
    limg,lal=Ly['눈_L윗속눈썹']; lp=base[(lal>150)&(lum<90)]; lash=np.median(lp,0) if len(lp)>20 else np.array([32,24,24])
    mx0,my0,mx1,my1=MD[str(i)]
    reg=base[my0-1:my1+2,mx0:mx1+1]; rl=reg.mean(2); dk=reg[rl<=np.percentile(rl,8)]
    lipline=np.median(dk,0)*0.95
    if lipline.mean()>122: lipline=lipline*122/lipline.mean()
    lipo=lipline*0.9
    PAL[P]=dict(skin=hexc(skin),skin_sh=hexc(skin_sh),skin_sh2=hexc(skin_sh2),line_sk=hexc(line_sk),lash=hexc(lash),lipline=hexc(lipline))
    LASH=hexc(lash); LIP=hexc(lipline); LIPO=hexc(lipo)
    layers={}
    # blush
    mcy=(my0+my1)/2
    by=ecy+0.55*(mcy-ecy)+ov.get('blush_dy',0)
    cs=[(IL[0]-0.07*sp+ov.get('blush_dxL',0),by,0.22*sp,0.10*sp),(IR[0]+0.07*sp+ov.get('blush_dxR',0),by,0.21*sp,0.095*sp)]
    defs=''.join(f'<radialGradient id="blushG{k}" cx="{cx:.1f}" cy="{cy:.1f}" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({cx:.1f} {cy:.1f}) scale({rx:.1f} {ry:.1f}) translate({-cx:.1f} {-cy:.1f})"><stop offset="0" stop-color="#F39A9A" stop-opacity="0.62"/><stop offset="0.55" stop-color="#F5A8A4" stop-opacity="0.32"/><stop offset="1" stop-color="#F7B4AE" stop-opacity="0"/></radialGradient>' for k,(cx,cy,rx,ry) in enumerate(cs))
    hat=''
    for cx,cy,_,_ in cs:
        for dx in (-9,-2,5):
            hat+=f'<path d="M{cx+dx*s-2.5*s:.1f},{cy+3.5*s:.1f} L{cx+dx*s+2.5*s:.1f},{cy-3.5*s:.1f}" stroke="#E0707A" stroke-width="1.3" stroke-linecap="round"/>'
    el=''.join(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#blushG{k})"/>' for k,(cx,cy,rx,ry) in enumerate(cs))
    layers['blush']=svg(f'<g id="blush_soft">{el}</g><g id="blush_hatch" opacity="0.45">{hat}</g>',defs)
    # eye highlight
    hl=''
    for side,(cx,cy,rx,ry) in (('L',IL),('R',IR)):
        k=rx/17
        bx,by_=cx-0.30*rx,cy-0.44*ry; sx,sy=cx+0.41*rx,cy+0.52*ry; tx,ty=cx+0.59*rx,cy-0.84*ry
        hl+=f'<g id="hl_{side}"><circle id="glow_{side}" cx="{bx:.1f}" cy="{by_:.1f}" r="{5.5*k:.2f}" fill="#FFFFFF" opacity="0.45"/><circle cx="{bx:.1f}" cy="{by_:.1f}" r="{3.1*k:.2f}" fill="#FFFFFF"/><circle cx="{sx:.1f}" cy="{sy:.1f}" r="{1.6*k:.2f}" fill="#FFFFFF" opacity="0.9"/><path d="{star(tx,ty,4.2*k)}" fill="#FFFFFF" opacity="0.95"/></g>'
    layers['eye_highlight']=svg(hl)
    # forehead shadow
    lt=min(e['L_윗속눈썹'][1],e['R_윗속눈썹'][1]); lt=max(e['L_윗속눈썹'][1],e['R_윗속눈썹'][1])
    y1=lt+22+ov.get('fh_dy',0); y0=y1-1.07*sp*1.0; hw=1.11*sp
    x0,x1=emx-hw+ov.get('fh_dx',0),emx+hw+ov.get('fh_dx',0)
    if 'fh_y' in ov: y0,y1=ov['fh_y']
    defs=(f'<linearGradient id="fhG" x1="0" y1="{y0:.1f}" x2="0" y2="{y1:.1f}" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#0D0B1A" stop-opacity="0.7"/><stop offset="0.55" stop-color="#0D0B1A" stop-opacity="0.38"/>'
          '<stop offset="1" stop-color="#0D0B1A" stop-opacity="0"/></linearGradient>'
          '<filter id="fhB" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>')
    fx0,fy0,fx1,fy1=x0+10,y0+8,x1-10,y1-6
    layers['forehead_shadow']=svg(f'<rect id="forehead_shadow_panel" x="{fx0:.1f}" y="{fy0:.1f}" width="{fx1-fx0:.1f}" height="{fy1-fy0:.1f}" rx="{44*s:.1f}" ry="{40*s:.1f}" fill="url(#fhG)" filter="url(#fhB)"/>',defs)
    # happy eyes
    for side,(cx,cy,rx,ry) in (('L',IL),('R',IR)):
        cx0,cy0,cx1,cy1=e[f'{side}_감은눈']; w=(cx1-cx0)*ov.get('happy_w',1.0)
        hw_=w/2-1; ey=cy0+6*w/72+ov.get('happy_dy',0)
        tilt=ov.get('tilt',0)
        p0=(cx-hw_,ey+(2 if side=='L' else -1)*w/72+tilt); p2=(cx+hw_,ey+(0 if side=='L' else -3)*w/72-tilt)
        apex=(cx,min(p0[1],p2[1])-0.155*w)
        thick=3.6*w/72; u=w/72
        c=((4*apex[0]-p0[0]-p2[0])/2,(4*apex[1]-p0[1]-p2[1])/2)
        body=tapered(p0,c,p2,thick,n=30,ends=0.12)
        if side=='L': f0=(p0[0]+3*u,p0[1]-2.5*u); f1=(p0[0]-7*u,p0[1]+3*u)
        else: f0=(p2[0]-3*u,p2[1]-1*u); f1=(p2[0]+8*u,p2[1]+3.5*u)
        fl=tapered(f0,((f0[0]+f1[0])/2,(f0[1]+f1[1])/2-1),f1,2.2*u,n=10,ends=0.1)
        layers[f'eye_happy_{side}']=svg(f'<path d="{body}" fill="{LASH}"/><path d="{fl}" fill="{LASH}"/>')
    # mouth smile
    mcx=(mx0+mx1)/2+ov.get('mouth_dx',0); mw=max(mx1-mx0,0.2*sp)*ov.get('smile_w',1.0); ly=my0+1.2+ov.get('mouth_dy',0)
    a0=(mcx-mw/2,ly-0.6); a2=(mcx+mw/2,ly-1.0); sag=0.19*mw*ov.get('sag',1.0)
    sm=tapered(a0,(mcx,ly+sag),a2,2.0*max(s,0.85),n=26,ends=0.2)
    layers['mouth_smile']=svg(f'<ellipse cx="{mcx:.1f}" cy="{ly+sag/2+1:.1f}" rx="{0.2*mw:.1f}" ry="{2.4*s:.1f}" fill="#F2B4AC" opacity="0.55"/><path d="{sm}" fill="{LIP}"/>')
    # mouth open
    ow=max(mx1-mx0,0.24*sp)*ov.get('open_w',1.0); oh=0.48*ow*ov.get('open_h',1.0); X0=mcx-ow/2; X1=mcx+ow/2; T=ly-1; B=T+oh
    q=lambda f:X0+f*ow
    top=f'M{X0:.1f},{T:.1f} Q{mcx:.1f},{T+0.07*ow:.1f} {X1:.1f},{T-0.01*ow:.1f}'
    shape=top+f' C{X1-0.05*ow:.1f},{T+0.6*oh:.1f} {mcx+0.22*ow:.1f},{B:.1f} {mcx:.1f},{B:.1f} C{mcx-0.22*ow:.1f},{B:.1f} {X0+0.05*ow:.1f},{T+0.6*oh:.1f} {X0:.1f},{T:.1f} Z'
    defs=f'<linearGradient id="moG" x1="0" y1="{T:.1f}" x2="0" y2="{B:.1f}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5A1A2A"/><stop offset="1" stop-color="#B4485C"/></linearGradient>'
    th=0.1*ow
    teeth=f'M{q(.07):.1f},{T+0.02*ow:.1f} Q{mcx:.1f},{T+0.09*ow:.1f} {q(.94):.1f},{T+0.01*ow:.1f} L{q(.92):.1f},{T+0.01*ow+th:.1f} Q{mcx:.1f},{T+0.09*ow+th*1.1:.1f} {q(.09):.1f},{T+0.02*ow+th:.1f} Z'
    tg=B-0.03*ow
    tongue=f'M{q(.25):.1f},{tg:.1f} C{q(.28):.1f},{tg-0.17*ow:.1f} {q(.72):.1f},{tg-0.17*ow:.1f} {q(.75):.1f},{tg:.1f} C{q(.64):.1f},{tg+0.035*ow:.1f} {q(.36):.1f},{tg+0.035*ow:.1f} {q(.25):.1f},{tg:.1f} Z'
    upper=tapered((X0-0.5,T+0.2),(mcx,T+0.07*ow),(X1+0.5,T-0.01*ow-0.2),2.4*max(s,0.85),n=24,ends=0.35)
    lower=f'M{X0+0.2:.1f},{T+0.8:.1f} C{X0+0.05*ow:.1f},{T+0.6*oh:.1f} {mcx-0.22*ow:.1f},{B+0.1:.1f} {mcx:.1f},{B+0.1:.1f} C{mcx+0.22*ow:.1f},{B+0.1:.1f} {X1-0.05*ow:.1f},{T+0.6*oh:.1f} {X1-0.2:.1f},{T:.1f}'
    layers['mouth_open']=svg(f'<g id="mouth_open"><path id="mouth_inside" d="{shape}" fill="url(#moG)"/><path id="tongue" d="{tongue}" fill="#E27C88"/><path id="teeth_upper" d="{teeth}" fill="#F7F0E6"/><path id="lip_upper_line" d="{upper}" fill="{LIPO}"/><path id="lip_lower_line" d="{lower}" fill="none" stroke="{LIPO}" stroke-width="1.5" stroke-linecap="round"/></g>',defs)
    od=f'/tmp/figparts/{P}/svg'; os.makedirs(od,exist_ok=True)
    for k,v in layers.items(): open(f'{od}/{P}_{k}.svg','w').write(v)
    return layers
ids=[int(x) for x in sys.argv[1:]] or list(range(1,16))
for i in ids: make(i); print(i,PAL[f'{i:02d}'])
