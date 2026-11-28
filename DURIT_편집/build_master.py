#!/usr/bin/env python3
"""DURIT 9:16 master assembly (ffmpeg) — rev6 (picture lock 27.33s). Run: python3 -I build.py <workdir>"""
import subprocess, sys, os

W = sys.argv[1]
os.chdir(W)
os.makedirs('seg', exist_ok=True)
FPS = 30
FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FR = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FM = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-an']

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-6000:]); sys.exit(1)

DELOGO = 'delogo=x=852:y=1692:w=98:h=98'          # generator ✦ watermark
INTERP = 'minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
DARKEN = 'eq=brightness=-0.045:gamma=0.92:saturation=0.97,vignette=angle=PI/4.2'   # bright studio -> dark world
CRUSH = 'colorlevels=rimin=0.15:gimin=0.15:bimin=0.15'                             # charcoal bg -> pure black

# id, clip, in, edit_dur, ext(overlap into next), speed, extra
SEGS = [
    ('S1A', 'c01', 1.60, 2.0, 0.00, 1.00, {'fadein': 0.2, 'padbot': True}),
    ('S1B', 'c02', 1.10, 0.6, 0.15, 1.10, {}),
    ('S1C', 'c04', 2.20, 0.7, 0.00, 1.00, {}),
    ('S2A', 'c03', 1.50, 1.4, 0.00, 1.00, {}),                       # LED on ~0.9s, cut 0.5s later
    ('S2C', 'c06', 1.20, 2.4, 0.00, 1.00, {}),
    ('S3A', 'c07_bgs', 0.04, 2.65, 0.20, 0.95, {'interp': True, 'wave': True, 'dark': True}),
    ('S3B', 'c09', 1.20, 2.5, 0.00, 1.00, {}),
    ('S4A', 'c08', 0.65, 1.4, 0.00, 1.00, {}),                       # blue->red at ~0.5s
    ('S4B', 'c11_bgs', 0.20, 3.5, 0.00, 1.30, {'zoom': (1.05, 1.10), 'zoomy': 'bottom', 'dark': True}),
    ('S5A', 'c13', 0.90, 1.9, 0.25, 1.00, {'hud': True}),
    ('S5B', 'c12', 0.85, 2.8, 0.25, 1.00, {}),
    ('S6A', 'c15', 1.10, 2.5, 0.00, 1.00, {'crush': True}),
    ('S6B', 'c16', 0.60, 3.0, 0.00, 1.00, {'zoom': (1.02, 1.00), 'endshrink': True}),
]
XF = {'S1B': 'hblur', 'S3A': 'zoomin', 'S5A': 'fadewhite', 'S5B': 'fade'}
NF = {s[0]: round((s[3] + s[4]) * FPS) for s in SEGS}            # frames per rendered segment

for sid, clip, tin, dur, ext, spd, x in SEGS:
    out_d = dur + ext
    if os.environ.get('SKIPSEG') and os.path.exists(f'seg/{sid}.mp4') and sid not in os.environ.get('REDO', '').split(','):
        continue
    src_d = out_d * spd + 0.1
    if sid == 'S3A':
        src_d = min(src_d, 2.93 - tin)          # source flips face at 3.0s
    inputs = ['-ss', f'{tin:.3f}', '-t', f'{src_d:.3f}', '-i', f'clips/{clip}.mp4']
    v = f'[0:v]{DELOGO},setpts=(PTS-STARTPTS)/{spd}'
    v += f',{INTERP}' if x.get('interp') else f',fps={FPS}'
    v += ',scale=1080:1920:flags=lanczos,setsar=1'
    if x.get('padbot'):
        v += ',crop=1080:1640:0:0,pad=1080:1920:0:0:color=0x080909'
    if x.get('cropbot'):
        v += ',crop=iw*0.85:ih*0.85:(iw-ow)/2:0,scale=1080:1920:flags=lanczos'
    if x.get('dark'):
        v += ',' + DARKEN
    if x.get('crush') or x.get('endshrink'):
        v += ',' + CRUSH
    if x.get('zoom'):
        z0, z1 = x['zoom']
        cy = '(ih-1920)' if x.get('zoomy') == 'bottom' else '(ih-1920)/2'
        v += (f",scale=w='trunc(1080*({z0}+({z1}-{z0})*t/{out_d})/2)*2':h=-2:eval=frame:flags=bicubic,"
              f"crop=1080:1920:(iw-1080)/2:{cy}")
    fc = [v + '[v0]']
    last = 'v0'; n_in = 1
    if x.get('padbot'):
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/grad_s1a.png']
        fc.append(f'[{last}][{n_in}:v]overlay=x=0:y=1380:format=auto:shortest=1[vp]'); last = 'vp'; n_in += 1
    if x.get('endshrink'):  # product smaller in upper 2/3 on pure black, wide feather
        fc.append(f'[{last}]crop=1080:1650:0:0,scale=842:-2,format=rgba,'
                  "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                  "a='255*pow(min(1,min(min(X/150,(W-1-X)/150),min(Y/90,(H-1-Y)/170))),1.6)'[efg]")
        fc.append(f'color=c=black:s=1080x1920:r={FPS}:d={out_d}[ebg]')
        fc.append('[ebg][efg]overlay=x=119:y=40:format=auto:shortest=1[ev]')
        last = 'ev'
    if x.get('wave'):
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/wave.png']
        fc.append(f"[{n_in}:v]format=rgba,crop=610:417:225:766,"
                  f"scale=w='trunc(300*(1+0.08*sin(2*PI*t*1.6))/2)*2':h=-2:eval=frame,"
                  f"colorchannelmixer=aa=0.35,fade=t=in:st=0.4:d=0.5:alpha=1,fade=t=out:st={out_d-0.5}:d=0.4:alpha=1[wv]")
        fc.append(f"[{last}][wv]overlay=x='755-w/2':y='960-h/2':format=auto:shortest=1[v2]"); last = 'v2'; n_in += 1
    if x.get('hud'):  # bracket frame flickers in, 09:59 -> 10:00, then device LEDs go dark
        inputs += ['-loop', '1', '-t', f'{out_d}', '-i', 'assets/hud_frame.png']
        fc.append(f"[{n_in}:v]format=rgba,"
                  f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*if(lt(T,0.1),0,if(lt(T,0.133),0.8,if(lt(T,0.166),0.3,1)))'[hd]")
        fc.append(f"[{last}][hd]overlay=x=630:y=800:format=auto:shortest=1[v4]"); last = 'v4'; n_in += 1
        dig = f"drawtext=fontfile={MONO}:fontsize=74:fontcolor=0xE8FFF4:x=840-text_w/2:y=838"
        fc.append(f"[{last}]{dig}:text='09\\:59':enable='between(t,0.10,0.60)',"
                  f"{dig}:text='10\\:00':enable='gte(t,0.60)'[v4b]"); last = 'v4b'
    if x.get('fadein'):
        fc.append(f"[{last}]fade=t=in:st=0:d={x['fadein']}[v5]"); last = 'v5'
    fc.append(f'[{last}]tpad=stop_mode=clone:stop_duration=0.3,trim=end_frame={NF[sid]},setpts=PTS-STARTPTS[out]')
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[out]', *ENC, f'seg/{sid}.mp4'])
    print('seg', sid, NF[sid])

# ---- join (sequential chain: xfade where marked, hard cut elsewhere) + timeline
inputs, fc, T = [], [], {}
for s in SEGS:
    inputs += ['-i', f'seg/{s[0]}.mp4']
for j in range(len(SEGS)):
    fc.append(f'[{j}:v]fps={FPS},settb=1/{FPS},format=yuv420p[s{j}]')
acc, L = '[s0]', NF[SEGS[0][0]]; T[SEGS[0][0]] = 0
for j in range(1, len(SEGS)):
    prev, cur = SEGS[j-1], SEGS[j]
    if prev[0] in XF:
        xf = round(prev[4] * FPS)
        off = L - xf
        fc.append(f'{acc}[s{j}]xfade=transition={XF[prev[0]]}:duration={xf/FPS:.4f}:offset={off/FPS:.4f},settb=1/{FPS}[a{j}]')
        T[cur[0]] = off / FPS; L = off + NF[cur[0]]
    else:
        fc.append(f'{acc}[s{j}]concat=n=2:v=1:a=0,settb=1/{FPS}[a{j}]')
        T[cur[0]] = L / FPS; L += NF[cur[0]]
    acc = f'[a{j}]'
TOTAL = L / FPS
END = {s[0]: T[s[0]] + s[3] for s in SEGS}                      # visual end of each cut
print('timeline', {k: round(v, 2) for k, v in T.items()}, 'total', TOTAL)

def a_fade(t0, t1, f=0.2, fout=True):
    if not fout:
        return f"alpha='if(lt(t,{t0}),0,if(lt(t,{t0+f}),(t-{t0})/{f},1))'"
    return f"alpha='if(lt(t,{t0}),0,if(lt(t,{t0+f}),(t-{t0})/{f},if(lt(t,{t1-f}),1,if(lt(t,{t1}),({t1}-t)/{f},0))))'"

def dt(text, t0, t1, size, y, color='white', font=FB, x='(w-text_w)/2', extra='', expand=False, fout=True):
    if not expand:
        text = text.replace(':', r'\:').replace("'", r"\'")
    exp = '' if expand else ':expansion=none'
    return (f"drawtext=fontfile={font}{exp}:text='{text}':fontsize={size}:fontcolor={color}:x={x}:y={y}:"
            f"{a_fade(t0, t1, fout=fout)}:enable='between(t,{t0:.3f},{t1-0.001:.3f})'{extra}")

SH = ':shadowcolor=black@0.8:shadowx=2:shadowy=3'
SHN = ':shadowcolor=black@0.7:shadowx=1:shadowy=2'
NOTE = '* [시험기관] · [대상 n명] · [측정 시점] · [병행 제품] 조건 인체적용시험 결과'

def countup(t0, value, decimals, prefix=''):
    p = f'max(0,min(1,(t-{t0:.3f})/0.6))'
    p = f'(1-pow(1-{p},3))'                                    # ease-out
    if decimals:
        s = round(value * 100)
        return (f"{prefix}%{{eif\\:floor({s}*{p}/100)\\:d}}.%{{eif\\:mod(floor({s}*{p}),100)\\:d\\:2}}\\\\%")
    return f"{prefix}%{{eif\\:floor({value}*{p})\\:d}}\\\\%"

NOTES = {
    'S3B': ['* (주)스킨메드 임상시험센터 · 2025.01.06~01.21 · 성인 20명 (손 흡수 대비)',
            '듀플로우 니아피디알엔 에센스+듀릿 2주간 1일 2회 사용 · 개인차 있음'],
    'S4B': ['* (주)스킨메드 임상시험센터 · 2025.01.06~01.21 · 성인 20명',
            '듀플로우 니아피디알엔 에센스+듀릿 2주간 1일 2회 사용 · 개인차 있음'],
    'S5B': ['* 한국피부과학연구원 · 2025.02.10~03.19 · 성인 22명 · 1회 사용 직후',
            '듀플로우 바쿠타민 에센스 기준 · 연출된 이미지 · 개인차 있음'],
}
NSH = ':shadowcolor=black@0.75:shadowx=1:shadowy=1'

def stat(label, value, decimals, prefix, t0, t1, note, fout=True):
    import math
    t0 = math.ceil(t0 * FPS - 1e-6) / FPS          # snap to frame grid -> first visible value is exactly 0
    tl = t0 + 0.15
    return [
        dt(label, t0, t1, 44, 1230, font=FB, extra=SH, fout=fout),
        f"drawbox=x='540-min(1,max(0,(t-{tl:.3f})/0.5))*190':y=1300:w='max(1,min(1,max(0,(t-{tl:.3f})/0.5))*380)':h=2:"
        f"color=0x8DFD00@0.9:t=fill:enable='between(t,{tl:.3f},{t1-0.04 if fout else t1-0.001:.3f})'",
        dt(countup(t0 + 1/FPS, value, decimals, prefix), t0, t1, 140, 1318, color='0x8DFD00', extra=SH, expand=True, fout=fout),
        dt(note[0], t0, t1, 23, 1566, color='white@0.78', font=FR, extra=NSH, fout=fout),
        dt(note[1], t0, t1, 23, 1597, color='white@0.78', font=FR, extra=NSH, fout=fout),
    ]

txt = []
# hook (00.2 - end of S1): benefit first
hook_end = 1.85                      # S1A ends at 2.00 -> nothing left on S1B/S1C
assert hook_end < END['S1A']
txt += [dt('하루 10분, 미세전류 홈케어', 0.20, hook_end, 50, 236, font=FB, extra=SH),
        dt('화장품 흡수 300%*', 0.20, hook_end, 58, 300, color='0x8DFD00', extra=SH),
        dt('* 시험 조건은 본편 하단 표기 참조', 0.20, hook_end, 23, 1592, color='white@0.78', font=FR, extra=NSH)]
txt += stat('화장품 흡수', 300, 0, '', T['S3B'] + 0.2, END['S3B'], NOTES['S3B'], fout=False)
txt += stat('이중턱 리프팅', 16.79, 2, '+', T['S4B'] + 0.3, END['S4B'] - 0.1, NOTES['S4B'])
txt += stat('1회 사용 직후 광채', 43.24, 2, '+', T['S5B'] + 0.25, END['S5B'] - 0.05, NOTES['S5B'])
e0 = T['S6B']
txt += [dt('Your Skin Coach, DURIT', e0 + 0.45, TOTAL + 1, 50, 1500, font=FR),
        dt('2025 COSMOPROF AWARDS · FINALIST', e0 + 0.7, TOTAL + 1, 27, 1585, color='white@0.8', font=FR)]

n = len(SEGS)
inputs += ['-loop', '1', '-t', f'{TOTAL}', '-i', 'assets/logo.png',
           '-loop', '1', '-t', f'{TOTAL}', '-i', 'assets/tag_blue.png',
           '-loop', '1', '-t', f'{TOTAL}', '-i', 'assets/tag_red.png']
b0, b1 = T['S3A'] + 0.25, END['S3B']
r0, r1 = T['S4A'] + 0.55, END['S4B'] - 0.15
GW = {'S3B': (T['S3B'] + 0.05, END['S3B'], False), 'S4B': (T['S4B'] + 0.1, END['S4B'] - 0.1, True),
      'S5B': (T['S5B'] + 0.1, END['S5B'] - 0.05, True)}
inputs += ['-loop', '1', '-t', f'{TOTAL}', '-i', 'assets/grad_note.png']
fc.append(f'[{n+3}:v]format=rgba,split=3[gn0][gn1][gn2]')
for i, (k, (g0, g1, fo)) in enumerate(GW.items()):
    fo_s = f',fade=t=out:st={g1-0.25:.3f}:d=0.25:alpha=1' if fo else ''
    fc.append(f'[gn{i}]fade=t=in:st={g0:.3f}:d=0.25:alpha=1{fo_s}[gq{i}]')
fc.append(f"{acc}[gq0]overlay=x=0:y=1440:enable='between(t,{GW['S3B'][0]:.3f},{GW['S3B'][1]-0.001:.3f})':format=auto[gg0]")
fc.append(f"[gg0][gq1]overlay=x=0:y=1440:enable='between(t,{GW['S4B'][0]:.3f},{GW['S4B'][1]:.3f})':format=auto[gg1]")
fc.append(f"[gg1][gq2]overlay=x=0:y=1440:enable='between(t,{GW['S5B'][0]:.3f},{GW['S5B'][1]:.3f})':format=auto[gg2]")
acc = '[gg2]'
fc.append(f'[{n}:v]format=rgba,split[lgA][lgB]')
fc.append(f'[lgA]scale=320:-2,fade=t=in:st=0.20:d=0.2:alpha=1,fade=t=out:st={hook_end-0.2:.3f}:d=0.2:alpha=1[lg1]')
fc.append(f'[lgB]scale=440:-2,fade=t=in:st={e0+0.2:.3f}:d=0.5:alpha=1[lg2]')
fc.append(f'[{n+1}:v]format=rgba,scale=trunc(iw*1.056/2)*2:-2,fade=t=in:st={b0:.3f}:d=0.25:alpha=1[tb]')
fc.append(f'[{n+2}:v]format=rgba,scale=trunc(iw*1.056/2)*2:-2,fade=t=in:st={r0:.3f}:d=0.2:alpha=1,fade=t=out:st={r1-0.25:.3f}:d=0.25:alpha=1[tr]')
fc.append(f"{acc}[lg1]overlay=x=(W-w)/2:y=112:enable='between(t,0.20,{hook_end:.3f})':format=auto[g1]")
fc.append(f"[g1][lg2]overlay=x=(W-w)/2:y=1335:enable='gte(t,{e0:.3f})':format=auto[g2]")
fc.append(f"[g2][tb]overlay=x=64:y=300:enable='between(t,{b0:.3f},{b1-0.001:.3f})':format=auto[g3]")
fc.append(f"[g3][tr]overlay=x=64:y=300:enable='between(t,{r0:.3f},{r1:.3f})':format=auto[g4]")
fc.append('[g4]' + ','.join(txt) + f',trim=duration={TOTAL:.4f},format=yuv420p[vout]')
inputs += ['-f', 'lavfi', '-t', f'{TOTAL}', '-i', 'anullsrc=r=48000:cl=stereo']
run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc),
     '-map', '[vout]', '-map', f'{n+4}:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
     '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k',
     '-movflags', '+faststart', '-t', f'{TOTAL:.4f}', 'DURIT_master.mp4'])
with open('timeline.txt', 'w') as f:
    for s in SEGS:
        f.write(f'{s[0]}\t{T[s[0]]:.2f}\t{END[s[0]]:.2f}\n')
    f.write(f'TOTAL\t{TOTAL:.2f}\n')
print('master done', TOTAL)
