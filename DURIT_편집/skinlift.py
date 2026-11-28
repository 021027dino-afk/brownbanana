#!/usr/bin/env python3
"""Lift skin-tone midtones only. usage: skinlift.py <workdir> <in_clip> <out_clip> <amount e.g. 0.10>
Skin mask = warm hue band (R-B high, R>G>B); neutral charcoal plate, graphite device, lime grip and
blue/green waves fall outside it, so they stay untouched. Lift peaks at mid-grey and fades to 0 at
black/white, so highlights don't clip and the background never brightens."""
import sys, os, glob, subprocess, shutil
import numpy as np
from PIL import Image, ImageFilter

W, src, dst, k = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
os.chdir(W)
fd = f'skin/{src}'
shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd + '/in'); os.makedirs(fd + '/out')
subprocess.run(['ffmpeg', '-v', 'error', '-i', f'clips/{src}.mp4', '-vsync', '0', f'{fd}/in/%04d.png'], check=True)

def ss(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

for f in sorted(glob.glob(f'{fd}/in/*.png')):
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    w = ss(((r - b) * 255 - 16) / 22)               # warm hue: R-B 16..38 ramps in
    w *= ss(((r - g) * 255 + 4) / 10)               # R >= G (rejects lime green)
    w *= ss((y * 255 - 25) / 30)                    # ignore near-black shadows
    w = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    yg = np.power(np.clip(y, 0, 1), 1.0 / (1.0 + k))      # gamma lift: strongest in mids, 0 at black/white
    yn = y + w * (yg - y)
    ratio = np.where(y > 1e-4, yn / np.maximum(y, 1e-4), 1)[..., None]
    o = a * ratio
    over = np.clip(o.max(-1, keepdims=True) - 1, 0, None)     # soft-clip: roll hot channels toward white
    o = np.clip(o - over * 0.5, 0, 1)
    Image.fromarray((o * 255 + 0.5).astype(np.uint8)).save(f'{fd}/out/{os.path.basename(f)}')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', f'{fd}/out/%04d.png',
                '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'clips/{dst}.mp4'], check=True)
print('done', dst)
