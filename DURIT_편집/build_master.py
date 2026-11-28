#!/usr/bin/env python3
"""DURIT 30s 9:16 master assembly (ffmpeg). Run: python3 -I build.py <workdir>"""
import subprocess, sys, os

W = sys.argv[1]
os.chdir(W)
os.makedirs('seg', exist_ok=True)
FPS = 30
FONT_B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FONT_R = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-an']

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); sys.exit(1)

BASE = f'fps={FPS},scale=1080:1920:flags=lanczos,setsar=1'

# id, clip, in, edit_dur, ext(overlap into next), speed, extra
SEGS = [
    ('S1A', 'c01', 0.80, 2.2, 0.00, 1.0, {'fadein': 0.3, 'cropbot': True}),
    ('S1B', 'c02', 0.90, 1.0, 0.15, 1.1, {}),
    ('S1C', 'c04', 2.00, 0.8, 0.00, 1.0, {}),
    ('S2A', 'c03', 1.60, 2.0, 0.00, 1.0, {}),
    ('S2B', 'c05', 1.00, 0.8, 0.00, 1.0, {'grade': 'S2B'}),
    ('S2C', 'c06', 0.80, 2.2, 0.00, 1.0, {}),
    ('S3A', 'c07', 0.20, 3.5, 0.20, 1.0, {'wave': True}),
    ('S3B', 'c09', 1.20, 2.5, 0.00, 1.0, {}),
    ('S4A', 'c08', 0.65, 1.4, 0.00, 1.0, {}),
    ('S4B', 'c11', 0.20, 4.6, 0.00, 1.0, {'zoom': (1.05, 1.12), 'vector': True}),
    ('S5A', 'c13', 1.10, 1.3, 0.00, 1.0, {'hud': True}),
    ('S5B', 'c12', 1.50, 2.0, 0.20, 1.0, {'blurout': 0.4}),
    ('S5C', 'c14', 1.90, 0.7, 0.00, 1.0, {'blurin': 0.3}),
    ('S6A', 'c15', 1.10, 2.5, 0.25, 1.0, {}),
    ('S6B', 'c16', 1.40, 2.5, 0.00, 1.0, {'zoom': (1.02, 1.00)}),
]
XF = {'S1B': 'hblur', 'S3A': 'zoomin', 'S5B': 'fade', 'S6A': 'fade'}  # transition out of seg

for sid, clip, tin, dur, ext, spd, x in SEGS:
    out_d = dur + ext
    src_d = out_d * spd + 0.1
    inputs = ['-ss', f'{tin:.3f}', '-t', f'{src_d:.3f}', '-i', f'clips/{clip}.mp4']
    fc = [f'[0:v]setpts=(PTS-STARTPTS)/{spd},{BASE}']
    if x.get('grade'):  # S2B -> match warmer/brighter S2C
        fc[-1] += ',eq=brightness=0.015:saturation=1.04,colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02'
    if x.get('cropbot'):  # hide generator's shrinking bottom band in S1A
        fc[-1] += ',crop=iw*0.85:ih*0.85:(iw-ow)/2:0,scale=1080:1920:flags=lanczos'
    if x.get('zoom'):
        z0, z1 = x['zoom']
        fc[-1] += (f",scale=w='trunc(1080*({z0}+({z1}-{z0})*t/{out_d})/2)*2':h=-2:eval=frame:flags=bicubic,"
                   f"crop=1080:1920:(iw-1080)/2:(ih-1920)/2")
    fc[-1] += '[v0]'
    last = 'v0'; n_in = 1
    if x.get('blurout') or x.get('blurin'):
        fc.append(f'[{last}]split[sa][sb]')
        if x.get('blurout'):
            bo = x['blurout']
            fc.append(f'[sb]gblur=sigma=28,format=yuva420p,fade=t=in:st={out_d-bo:.3f}:d={bo}:alpha=1[bl]')
        else:
            fc.append(f"[sb]gblur=sigma=28,format=yuva420p,fade=t=out:st=0:d={x['blurin']}:alpha=1[bl]")
        fc.append('[sa][bl]overlay=format=auto[v1]'); last = 'v1'
    if x.get('wave'):  # S3A: screen-blend wave, pulsing scale
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/wave.png']
        fc.append(f"[{n_in}:v]format=rgba,scale=w='trunc(900*(1+0.12*sin(2*PI*t*1.6))/2)*2':h=-2:eval=frame,"
                  f"colorchannelmixer=aa=0.55,fade=t=in:st=0.3:d=0.4:alpha=1,fade=t=out:st={out_d-0.5}:d=0.4:alpha=1[wv]")
        fc.append(f"[{last}][wv]overlay=x='640-w/2':y='1050-h/2':format=auto:shortest=1[v2]"); last = 'v2'; n_in += 1
    if x.get('vector'):  # S4B: red lift vectors revealed bottom->top
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/vector.png']
        fc.append(f"[{n_in}:v]format=rgba,crop=640:720:160:700,scale=560:-2,colorchannelmixer=aa=0.75,"
                  f"fade=t=in:st=1.2:d=0.8:alpha=1,fade=t=out:st={out_d-0.6}:d=0.5:alpha=1[vc]")
        fc.append(f"[{last}][vc]overlay=x=560:y='260+max(0,(1-(t-1.2)/1.6))*220':format=auto:shortest=1[v3]"); last = 'v3'; n_in += 1
    if x.get('hud'):  # S5A: HUD to right empty space, hologram flicker 0->80->30->100
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/hud.png']
        fc.append(f"[{n_in}:v]format=rgba,crop=640:280:220:800,scale=400:-2,"
                  f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*if(lt(T,0.1),0,if(lt(T,0.133),0.8,if(lt(T,0.166),0.3,if(lt(T,0.2),1,1))))'[hd]")
        fc.append(f"[{last}][hd]overlay=x=640:y=780:format=auto:shortest=1[v4]"); last = 'v4'; n_in += 1
    if x.get('fadein'):
        fc.append(f"[{last}]fade=t=in:st=0:d={x['fadein']}[v5]"); last = 'v5'
    fc.append(f'[{last}]trim=duration={out_d:.3f},setpts=PTS-STARTPTS[out]')
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[out]', *ENC, f'seg/{sid}.mp4'])
    print('seg', sid, out_d)

# ---- join: xfade where specified, hard cut elsewhere
inputs, fc = [], []
for i, s in enumerate(SEGS):
    inputs += ['-i', f'seg/{s[0]}.mp4']
pieces = []  # list of labels after pairing
i = 0
while i < len(SEGS):
    sid, _, _, dur, ext, *_ = SEGS[i]
    if sid in XF:
        fc.append(f'[{i}:v][{i+1}:v]xfade=transition={XF[sid]}:duration={ext}:offset={dur:.3f}[p{i}]')
        pieces.append(f'[p{i}]'); i += 2
    else:
        pieces.append(f'[{i}:v]'); i += 1
fc.append(''.join(pieces) + f'concat=n={len(pieces)}:v=1:a=0[base]')

# ---- global graphics / text (absolute time)
def a_fade(t0, t1, f=0.25):
    return f"alpha='if(lt(t,{t0}),0,if(lt(t,{t0+f}),(t-{t0})/{f},if(lt(t,{t1-f}),1,if(lt(t,{t1}),({t1}-t)/{f},0))))'"

def dt(text, t0, t1, size, y, color='white', font=FONT_B, x='(w-text_w)/2', extra=''):
    text = text.replace(':', r'\:').replace("'", r"\'")
    return (f"drawtext=fontfile={font}:expansion=none:text='{text}':fontsize={size}:fontcolor={color}:x={x}:y={y}:"
            f"{a_fade(t0, t1)}:enable='between(t,{t0},{t1})'{extra}")

NOTE = '* [시험기관] · [대상 n명] · [측정 시점] · [병행 제품] 조건 인체적용시험 결과'
SH = ':shadowcolor=black@0.6:shadowx=0:shadowy=3'
txt = [
    dt('DURIT', 0.8, 2.0, 96, 1440, extra=SH + ':borderw=0'),
    # S3B
    dt('화장품 흡수', 12.7, 14.9, 52, 1250, extra=SH),
    dt('300%', 12.7, 14.9, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 12.7, 14.9, 30, 1560, color='white@0.9', font=FONT_R, extra=':box=1:boxcolor=black@0.5:boxborderw=14'),
    # S4B
    dt('이중턱 리프팅', 17.0, 20.8, 52, 1250, extra=SH),
    dt('+16.79%', 17.0, 20.8, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 17.0, 20.8, 30, 1560, color='white@0.9', font=FONT_R, extra=':box=1:boxcolor=black@0.5:boxborderw=14'),
    # S5B
    dt('1회 사용 직후 광채', 22.4, 24.3, 52, 1250, extra=SH),
    dt('+43.24%', 22.4, 24.3, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 22.4, 24.3, 30, 1560, color='white@0.9', font=FONT_R, extra=':box=1:boxcolor=black@0.5:boxborderw=14'),
]
n = len(SEGS)
inputs += ['-loop', '1', '-t', '30', '-i', 'assets/logo.png',
           '-loop', '1', '-t', '30', '-i', 'assets/endtitle.png',
           '-loop', '1', '-t', '30', '-i', 'assets/badge.png']
fc.append(f'[{n}:v]format=rgba,fade=t=in:st=0.8:d=0.4:alpha=1,fade=t=out:st=1.7:d=0.3:alpha=1[lg]')
fc.append(f'[{n+1}:v]format=rgba,scale=900:-2,fade=t=in:st=27.7:d=0.5:alpha=1[et]')
fc.append(f'[{n+2}:v]format=rgba,scale=230:-2,fade=t=in:st=28.1:d=0.5:alpha=1[bd]')
fc.append("[base][lg]overlay=x=(W-w)/2:y=230:enable='between(t,0.8,2.0)':format=auto[g1]")
fc.append("[g1][et]overlay=x=(W-w)/2:y=1190:enable='gte(t,27.7)':format=auto[g2]")
fc.append("[g2][bd]overlay=x=W-w-60:y=240:enable='gte(t,28.1)':format=auto[g3]")
fc.append('[g3]' + ','.join(txt) + ',trim=duration=30,format=yuv420p[vout]')
inputs += ['-f', 'lavfi', '-t', '30', '-i', 'anullsrc=r=48000:cl=stereo']
run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc),
     '-map', '[vout]', '-map', f'{n+3}:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
     '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k',
     '-movflags', '+faststart', '-t', '30', 'DURIT_30s_master.mp4'])
print('master done')
