import numpy as np,os
W,H=1024,1536
def svg(body,defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
# ring fitted to the gold rim pixels of base_06 (centerline): centre 453.5,227.5, rx 31.0, ry 29.8, tilt -7deg
cx,cy,rx,ry,ROT=453.5,227.5,31.0,29.8,-7
defs=('<linearGradient id="goldG" x1="424" y1="198" x2="484" y2="257" gradientUnits="userSpaceOnUse">'
      '<stop offset="0" stop-color="#E9D6BE"/><stop offset="0.35" stop-color="#C9A57A"/><stop offset="0.7" stop-color="#9A7650"/><stop offset="1" stop-color="#D8BE98"/></linearGradient>'
      '<linearGradient id="lensG" x1="424" y1="198" x2="484" y2="257" gradientUnits="userSpaceOnUse">'
      '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0.18"/><stop offset="0.5" stop-color="#EEF3FF" stop-opacity="0.15"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0.17"/></linearGradient>')
lens=f'<ellipse id="lens_glass" cx="{cx}" cy="{cy}" rx="{rx-1}" ry="{ry-1}" fill="url(#lensG)"/>'
glare=f'<path id="lens_glare" d="M{cx-21},{cy-11} Q{cx-12},{cy-22} {cx+1},{cy-24} Q{cx-10},{cy-19} {cx-18.5},{cy-8} Z" fill="#FFFFFF" opacity="0.2"/>'
rim=(f'<ellipse id="rim_outline" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#6E5038" stroke-width="3.0"/>'
     f'<ellipse id="rim_gold" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="url(#goldG)" stroke-width="1.6"/>'
     f'<ellipse id="rim_hilite" cx="{cx}" cy="{cy}" rx="{rx-0.3}" ry="{ry-0.3}" fill="none" stroke="#F6EBDC" stroke-width="0.6" stroke-dasharray="16 70" stroke-dashoffset="40" opacity="0.85"/>')
# chain hangs from the rim at x~437.5 (measured on base_06) down to y~291
hx,hy=437.5,256.5
loop=f'<circle id="chain_loop" cx="{hx}" cy="{hy}" r="2.0" fill="none" stroke="#7C5C41" stroke-width="1.8"/><circle cx="{hx}" cy="{hy}" r="2.0" fill="none" stroke="#D2B48C" stroke-width="0.8"/>'
links=''; y=hy+4.2; k=0
while y<290:
    x=hx+0.4*np.sin((y-hy)/9)
    if k%2==0: links+=f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="1.4" ry="2.2" fill="none" stroke="#7C5C41" stroke-width="1.5"/><ellipse cx="{x:.1f}" cy="{y:.1f}" rx="1.4" ry="2.2" fill="none" stroke="#D9BE96" stroke-width="0.6"/>'
    else: links+=f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="0.8" ry="2.1" fill="#B08E6E" stroke="#7C5C41" stroke-width="0.5"/>'
    y+=3.4; k+=1
os.makedirs('/tmp/figparts/06/svg',exist_ok=True)
open('/tmp/figparts/06/svg/06_monocle.svg','w').write(svg(f'<g id="monocle"><g id="lens_rim" transform="rotate({ROT} {cx} {cy})">{lens}{glare}{rim}</g>{loop}</g><g id="chain">{links}</g>',defs))
