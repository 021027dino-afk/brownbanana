#!/usr/bin/env python3
"""DURIT audio mix: VO (8 lines) + 19 SFX cues + BGM with sidechain ducking, mastered to -14 LUFS.
usage: python3 -I mix.py <workdir>   (expects audio/*.mp3 and DURIT_master.mp4)"""
import subprocess, sys, os
import numpy as np

W = sys.argv[1]; os.chdir(W)
A = 'audio'; os.makedirs(f'{A}/vo', exist_ok=True)
TOTAL = 27.3333
SR = 48000

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)

def peak_db(f, ss=0, t=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(ss)] + (['-t', str(t)] if t else []) + ['-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
    return 20 * np.log10(np.abs(x).max() + 1e-9)

# ---------- narration: cut the 8 lines out of the single take (boundaries from silencedetect)
# (pieces [(start,end),...] joined with a 0.2s breath, tempo, placement time)
VO = [
    ([(0.00, 3.33)],               1.00, 2.05),   # 단 한 번의 터치로 시작되는 생체전류 케어,
    ([(3.71, 5.01)],               1.00, 5.60),   # 듀플로우 듀릿.
    ([(5.43, 6.92), (7.46, 8.96)], 1.15, 7.08),   # 분당 칠천이백 회, 불규칙 미세 전류로,
    ([(9.13, 12.15)],              1.15, 10.02),   # 붓기는 비우고, 흡수는 완벽하게.
    ([(12.52, 15.69)],             1.00, 13.80),  # 열 자극 없이, 깊숙한 속탄력까지.
    ([(15.92, 16.83)],             1.00, 17.30),  # 하루 십 분,
    ([(17.22, 19.12)],             1.00, 19.40),  # 피부 스스로 살아나는 힘.
    ([(19.50, 22.41)],             1.00, 24.22),  # 당신의 피부 코치, 듀플로우 듀릿.
]
vo_files = []
for i, (pieces, tempo, at) in enumerate(VO):
    parts = []
    for k, (s, e) in enumerate(pieces):
        p = f'{A}/vo/l{i}_{k}.wav'
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s-0.03:.3f}', '-t', f'{e-s+0.08:.3f}', '-i', f'{A}/vo.mp3',
             '-af', f'aresample={SR},afade=t=in:d=0.02,afade=t=out:st={e-s+0.03:.3f}:d=0.05', '-ac', '2', p])
        parts.append(p)
    out = f'{A}/vo/line{i}.wav'
    if len(parts) == 1:
        filt = f'[0:a]atempo={tempo}[o]'; ins = ['-i', parts[0]]
    else:
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-t', '0.2', '-i', f'anullsrc=r={SR}:cl=stereo', f'{A}/vo/gap.wav'])
        ins = ['-i', parts[0], '-i', f'{A}/vo/gap.wav', '-i', parts[1]]
        filt = f'[0:a][1:a][2:a]concat=n=3:v=0:a=1,atempo={tempo}[o]'
    run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', filt, '-map', '[o]', out])
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout)
    vo_files.append((out, at, d))
    print(f'VO{i+1} {at:5.2f}-{at+d:5.2f}s ({d:.2f}s)')

# ---------- SFX cues: (file, abs time, trim start, trim dur, target peak dBFS)
TICKS = lambda t0: [('tick', t0 + 0.1 * k, 0.0, 0.08, -27 - k) for k in range(6)]
SFX = [
    ('laser',   0.85, 1.22, 0.95, -15),   # laser scan hits the gold head
    ('glint',   1.98, 0.00, 1.40, -14),   # S1B gold head glint
    ('whoosh',  2.25, 1.10, 0.90, -16),   # S1B -> S1C whip
    ('click',   3.95, 0.00, 0.25, -12),   # thumb presses power button
    ('boot',    4.12, 0.10, 1.90, -15),   # blue LED boots
    ('whoosh',  4.45, 1.10, 0.90, -25),   # S2C head glides on skin (soft)
    ('spark',   7.12, 0.00, 0.35, -15),   # S3A microcurrent spark (beat drop)
    ('spark',   7.95, 0.00, 0.35, -21),
    ('drop',    9.90, 2.55, 0.45, -16),   # S3B essence absorption droplets
    ('drop',   10.55, 2.55, 0.45, -19),
    ('drop',   11.25, 2.55, 0.45, -21),
    *TICKS(10.00),                        # 300% count-up
    ('click',  12.70, 0.00, 0.25, -11),   # S4A short click
    ('ding',   12.75, 0.12, 0.30, -13),   # blue -> red mode chime
    ('whoosh', 13.45, 1.10, 0.90, -23),   # S4B lifting glide
    *TICKS(13.97),                        # +16.79% count-up
    ('glitch', 17.20, 1.30, 0.45, -18),   # HUD hologram flicker
    ('ding',   17.74, 0.12, 0.30, -15),   # 09:59 -> 10:00
    ('off',    17.75, 1.20, 0.75, -16),   # LEDs power down (~18.25)
    ('impact', 19.01, 0.10, 1.60, -10),   # white flash
    ('sparkle', 19.40, 0.00, 2.50, -23),  # S5B glow shimmer
    *TICKS(19.33),                        # +43.24% count-up
    ('whoosh', 21.50, 1.10, 0.90, -16),   # S5B -> S6A
    ('sparkle', 21.90, 0.00, 2.80, -16),  # green light spiral
    ('jingle', 24.40, 0.20, 2.30, -11),   # brand logo sting
]

NOVO = bool(os.environ.get('NOVO'))          # music + SFX only version
inputs, fc, labels = [], [], []
n = 0
for f, at, d in ([] if NOVO else vo_files):
    g = -3.0 - peak_db(f)                                 # VO peaks at -3 dBFS
    inputs += ['-i', f]
    fc.append(f'[{n}:a]aresample={SR},volume={g:.2f}dB,adelay={int(at*1000)}:all=1,apad=whole_dur={TOTAL}[v{n}]')
    labels.append(f'[v{n}]'); n += 1
if not NOVO:
    fc.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0,atrim=0:{TOTAL},asplit=2[vo][vosc]')

sl = []
for i, (name, at, ts, td, tgt) in enumerate(SFX):
    f = f'{A}/sfx_{name}.mp3'
    g = tgt - peak_db(f, ts, td)
    inputs += ['-i', f]
    fc.append(f'[{n}:a]aresample={SR},atrim={ts}:{ts+td},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,'
              f'afade=t=out:st={max(0, td-0.12):.3f}:d=0.12,volume={g:.2f}dB,adelay={int(at*1000)}:all=1,apad=whole_dur={TOTAL}[s{i}]')
    sl.append(f'[s{i}]'); n += 1
fc.append(''.join(sl) + f'amix=inputs={len(sl)}:normalize=0,atrim=0:{TOTAL}[sfx]')

bg = f'{A}/bgm.mp3'
inputs += ['-i', bg]
fc.append(f'[{n}:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{TOTAL},volume={(-12 if NOVO else -15)-peak_db(bg)+1.4:.2f}dB,'
          f'afade=t=out:st={TOTAL-0.7:.3f}:d=0.7' + (
          # no VO: lift the quiet intro section of the track (+6 dB from 1.5s, back to 0 dB by 13.8s)
          ",volume='if(lt(t,1.5),1,if(lt(t,2.3),1+(t-1.5)/0.8,if(lt(t,13.0),2,if(lt(t,13.8),2-(t-13.0)/0.8,1))))':eval=frame"
          if NOVO else '') + '[bgr]')
# duck BGM under narration (~-4 dB)
if NOVO:
    fc.append('[bgr]anull[bgm]')
    fc.append('[sfx][bgm]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,'
              f'aresample={SR},apad=whole_dur={TOTAL},atrim=0:{TOTAL}[mix]')
else:
  fc.append('[bgr][vosc]sidechaincompress=threshold=0.03:ratio=4:attack=25:release=350:makeup=1[bgm]')
  fc.append('[vo][sfx][bgm]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,'
          f'aresample={SR},apad=whole_dur={TOTAL},atrim=0:{TOTAL}[mix]')
run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[mix]',
     '-c:a', 'pcm_s16le', f'{A}/DURIT_mix_novo.wav' if NOVO else f'{A}/DURIT_mix.wav'])
# separate stems for the editor
print('mix done')
