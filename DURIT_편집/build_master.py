#!/usr/bin/env python3
"""DURIT 30s 9:16 master assembly (ffmpeg) — rev2. Run: python3 -I build.py <workdir>"""
import subprocess, sys, os

W = sys.argv[1]
os.chdir(W)
os.makedirs('seg', exist_ok=True)
FPS = 30
FONT_B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FONT_R = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FONT_M = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-an']

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); sys.exit(1)

# generator watermark (✦) sits at x863-937 / y1703-1777 in every source clip
DELOGO = 'delogo=x=852:y=1692:w=98:h=98'
INTERP = 'minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'

# id, clip, in, edit_dur, ext(overlap into next), speed, extra
SEGS = [
    ('S1A', 'c01', 0.80, 2.2, 0.00, 1.0, {'fadein': 0.3, 'cropbot': True, 'liftup': 200}),
    ('S1B', 'c02', 0.90, 1.0, 0.15, 1.1, {}),
    ('S1C', 'c04', 2.00, 0.8, 0.00, 1.0, {}),
    ('S2A', 'c03', 1.60, 2.0, 0.00, 1.0, {}),
    ('S2B', 'c05', 1.00, 0.8, 0.00, 1.0, {'grade': 'S2B'}),
    ('S2C', 'c06', 1.30, 2.2, 0.00, 1.0, {}),
    # source jumps (face flips) at 3.0s -> use only 0.04-2.93s, slowed 0.78x
    ('S3A', 'c07', 0.04, 3.5, 0.20, 0.78, {'wave': True, 'interp': True}),
    ('S3B', 'c09', 1.20, 2.5, 0.00, 1.0, {}),
    ('S4A', 'c08', 0.65, 1.4, 0.00, 1.0, {}),
    ('S4B', 'c11', 0.20, 4.6, 0.00, 1.0, {'zoom': (1.05, 1.12)}),
    ('S5A', 'c13', 1.10, 1.3, 0.00, 1.0, {'hud': True}),
    ('S5B', 'c12', 1.50, 2.0, 0.20, 1.0, {'blurout': 0.4}),
    ('S5C', 'c14', 1.90, 0.7, 0.00, 1.0, {'blurin': 0.3}),
    ('S6A', 'c15', 1.10, 2.5, 0.25, 1.0, {}),
    ('S6B', 'c16', 1.40, 2.5, 0.00, 1.0, {'zoom': (1.02, 1.00), 'endshrink': True}),
]
XF = {'S1B': 'hblur', 'S3A': 'zoomin', 'S5B': 'fade', 'S6A': 'fade'}

for sid, clip, tin, dur, ext, spd, x in SEGS:
    out_d = dur + ext
    src_d = out_d * spd + 0.1
    if sid == 'S3A':
        src_d = min(src_d, 2.93 - tin)          # never reach the jump frame
    inputs = ['-ss', f'{tin:.3f}', '-t', f'{src_d:.3f}', '-i', f'clips/{clip}.mp4']
    v = f'[0:v]{DELOGO},setpts=(PTS-STARTPTS)/{spd}'
    v += f',{INTERP}' if x.get('interp') else f',fps={FPS}'
    v += ',scale=1080:1920:flags=lanczos,setsar=1'
    if x.get('grade'):
        v += ',eq=brightness=0.015:saturation=1.04,colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02'
    if x.get('cropbot'):   # hide generator's shrinking bottom band
        v += ',crop=iw*0.85:ih*0.85:(iw-ow)/2:0,scale=1080:1920:flags=lanczos'
    if x.get('liftup'):    # move product up, dark floor below for DURIT text
        L = x['liftup']
        v += f',crop=1080:{1920-L}:0:{L},pad=1080:1920:0:0:0x080909'
    if x.get('zoom'):
        z0, z1 = x['zoom']
        v += (f",scale=w='trunc(1080*({z0}+({z1}-{z0})*t/{out_d})/2)*2':h=-2:eval=frame:flags=bicubic,"
              f"crop=1080:1920:(iw-1080)/2:(ih-1920)/2")
    fc = [v + '[v0]']
    last = 'v0'; n_in = 1
    if x.get('liftup'):
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/grad300.png']
        fc.append(f'[{last}][{n_in}:v]overlay=x=0:y={1920-x["liftup"]-300}:format=auto:shortest=1[vl]')
        last = 'vl'; n_in += 1
    if x.get('endshrink'):  # S6B: product smaller, in upper 2/3; dark lower third for typography
        fc.append(f'[{last}]split[ea][eb]')
        fc.append('[ea]gblur=sigma=60,eq=brightness=-0.06[ebg]')
        fc.append("[eb]crop=1080:1536:0:0,scale=842:-2,format=rgba,"
                  "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                  "a='255*min(1,min(min(X/70,(W-1-X)/70),min(Y/40,(H-1-Y)/220)))'[efg]")
        fc.append('[ebg][efg]overlay=x=119:y=40:format=auto[es]')
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/grad900.png']
        fc.append(f'[es][{n_in}:v]overlay=x=0:y=1080:format=auto:shortest=1[ev]')
        last = 'ev'; n_in += 1
    if x.get('blurout') or x.get('blurin'):
        fc.append(f'[{last}]split[sa][sb]')
        if x.get('blurout'):
            bo = x['blurout']
            fc.append(f'[sb]gblur=sigma=28,format=yuva420p,fade=t=in:st={out_d-bo:.3f}:d={bo}:alpha=1[bl]')
        else:
            fc.append(f"[sb]gblur=sigma=28,format=yuva420p,fade=t=out:st=0:d={x['blurin']}:alpha=1[bl]")
        fc.append('[sa][bl]overlay=format=auto[v1]'); last = 'v1'
    if x.get('wave'):  # S3A: wave on the skin, right of the device body, low opacity
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/wave.png']
        fc.append(f"[{n_in}:v]format=rgba,crop=610:417:225:766,"
                  f"scale=w='trunc(420*(1+0.10*sin(2*PI*t*1.6))/2)*2':h=-2:eval=frame,"
                  f"colorchannelmixer=aa=0.35,fade=t=in:st=0.4:d=0.5:alpha=1,fade=t=out:st={out_d-0.5}:d=0.4:alpha=1[wv]")
        fc.append(f"[{last}][wv]overlay=x='820-w/2':y='960-h/2':format=auto:shortest=1[v2]"); last = 'v2'; n_in += 1
    if x.get('hud'):
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/hud.png']
        fc.append(f"[{n_in}:v]format=rgba,crop=640:280:220:800,scale=400:-2,"
                  f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*if(lt(T,0.1),0,if(lt(T,0.133),0.8,if(lt(T,0.166),0.3,1)))'[hd]")
        fc.append(f"[{last}][hd]overlay=x=640:y=780:format=auto:shortest=1[v4]"); last = 'v4'; n_in += 1
    if x.get('fadein'):
        fc.append(f"[{last}]fade=t=in:st=0:d={x['fadein']}[v5]"); last = 'v5'
    fc.append(f'[{last}]tpad=stop_mode=clone:stop_duration=0.3,trim=end_frame={round(out_d*FPS)},setpts=PTS-STARTPTS[out]')
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[out]', *ENC, f'seg/{sid}.mp4'])
    print('seg', sid, out_d)

# ---- join
inputs, fc = [], []
for s in SEGS:
    inputs += ['-i', f'seg/{s[0]}.mp4']
pieces = []; i = 0
while i < len(SEGS):
    sid, _, _, dur, ext, *_ = SEGS[i]
    if sid in XF:
        fc.append(f'[{i}:v][{i+1}:v]xfade=transition={XF[sid]}:duration={ext}:offset={dur:.3f}[p{i}]')
        pieces.append(f'[p{i}]'); i += 2
    else:
        pieces.append(f'[{i}:v]'); i += 1
fc.append(''.join(pieces) + f'concat=n={len(pieces)}:v=1:a=0[base]')

def a_fade(t0, t1, f=0.25):
    return f"alpha='if(lt(t,{t0}),0,if(lt(t,{t0+f}),(t-{t0})/{f},if(lt(t,{t1-f}),1,if(lt(t,{t1}),({t1}-t)/{f},0))))'"

def dt(text, t0, t1, size, y, color='white', font=FONT_B, x='(w-text_w)/2', extra=''):
    text = text.replace(':', r'\:').replace("'", r"\'")
    return (f"drawtext=fontfile={font}:expansion=none:text='{text}':fontsize={size}:fontcolor={color}:x={x}:y={y}:"
            f"{a_fade(t0, t1)}:enable='between(t,{t0},{t1})'{extra}")

NOTE = '* [시험기관] · [대상 n명] · [측정 시점] · [병행 제품] 조건 인체적용시험 결과'
SH = ':shadowcolor=black@0.85:shadowx=2:shadowy=3'          # thin drop shadow
NB = ':box=1:boxcolor=black@0.5:boxborderw=14'
txt = [
    dt('DURIT', 0.8, 1.95, 96, 1528, extra=SH),
    dt('화장품 흡수', 12.7, 14.9, 52, 1250, extra=SH),
    dt('300%', 12.7, 14.9, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 12.7, 14.9, 30, 1560, color='white@0.9', font=FONT_R, extra=NB),
    dt('이중턱 리프팅', 17.0, 20.8, 52, 1250, extra=SH),
    dt('+16.79%', 17.0, 20.8, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 17.0, 20.8, 30, 1560, color='white@0.9', font=FONT_R, extra=NB),
    dt('1회 사용 직후 광채', 22.4, 24.3, 52, 1250, extra=SH),
    dt('+43.24%', 22.4, 24.3, 150, 1315, color='0x8DFD00', extra=SH),
    dt(NOTE, 22.4, 24.3, 30, 1560, color='white@0.9', font=FONT_R, extra=NB),
    # S6B ending stack: [logo PNG y1270] -> tagline -> finalist line
    dt('Your Skin Coach, DURIT', 27.9, 30.5, 52, 1500, font=FONT_M),
    dt('2025 COSMOPROF AWARDS · FINALIST', 28.1, 30.5, 28, 1588, color='white@0.85', font=FONT_R),
]
n = len(SEGS)
inputs += ['-loop', '1', '-t', '30', '-i', 'assets/logo.png']
fc.append(f'[{n}:v]format=rgba,split[lgA][lgB]')
fc.append('[lgA]fade=t=in:st=0.8:d=0.4:alpha=1,fade=t=out:st=1.45:d=0.3:alpha=1[lg1]')
fc.append('[lgB]scale=440:-2,fade=t=in:st=27.7:d=0.5:alpha=1[lg2]')
fc.append("[base][lg1]overlay=x=(W-w)/2:y=165:enable='between(t,0.8,1.8)':format=auto[g1]")
fc.append("[g1][lg2]overlay=x=(W-w)/2:y=1335:enable='gte(t,27.7)':format=auto[g2]")
fc.append('[g2]' + ','.join(txt) + ',trim=duration=30,format=yuv420p[vout]')
inputs += ['-f', 'lavfi', '-t', '30', '-i', 'anullsrc=r=48000:cl=stereo']
run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc),
     '-map', '[vout]', '-map', f'{n+1}:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
     '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k',
     '-movflags', '+faststart', '-t', '30', 'DURIT_30s_master.mp4'])
print('master done')
