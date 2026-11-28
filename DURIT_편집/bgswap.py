#!/usr/bin/env python3
"""Replace bright studio background with charcoal plate. usage: bgswap.py <workdir> <clip> <mode:key|ai>"""
import sys, os, glob, subprocess, shutil
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

W, clip, mode = sys.argv[1], sys.argv[2], sys.argv[3]
os.chdir(W)
fd = f'bgw/{clip}'
shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd + '/in'); os.makedirs(fd + '/out')
subprocess.run(['ffmpeg', '-v', 'error', '-i', f'clips/{clip}.mp4', '-vsync', '0', f'{fd}/in/%04d.png'], check=True)
files = sorted(glob.glob(f'{fd}/in/*.png'))

# charcoal studio plate: soft lighter centre, darker edges (matches the dark cuts)
yy, xx = np.mgrid[0:1920, 0:1080]
d = np.sqrt(((xx - 540) / 900) ** 2 + ((yy - 820) / 1300) ** 2)
v = np.clip(1 - d, 0, 1) ** 1.3
plate = np.stack([24 + 30 * v, 26 + 31 * v, 27 + 31 * v], -1)
plate += np.random.default_rng(1).normal(0, 1.2, plate.shape)          # fine grain to avoid banding

KEY = {'key': (150, 22, True), 'key2': (128, 28, False)}   # lum min, chroma max, also bottom-left seed
def key_mask(a):
    lmin, cmax, bl = KEY[mode]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    m = (lum > lmin) & ((r - b) < cmax)
    m = ndimage.binary_opening(m, iterations=3)
    lab, _ = ndimage.label(m)
    keep = set(np.unique(lab[:, :6])) | (set(np.unique(lab[-6:, :400])) if bl else set())
    keep.discard(0)
    m = np.isin(lab, list(keep))
    m = ndimage.binary_closing(m, iterations=4)
    return m.astype(float)                                        # 1 = background

if mode == 'ai':
    from rembg import remove, new_session
    sess = new_session('u2net_human_seg')

masks = []
for f in files:
    im = Image.open(f).convert('RGB')
    if mode in KEY:
        masks.append(key_mask(np.asarray(im).astype(float)))
    else:
        fg = np.asarray(remove(im, session=sess, only_mask=True).convert('L')).astype(float) / 255
        masks.append(1 - fg)
masks = np.array(masks)
# temporal smoothing (3-frame average) to kill flicker
sm = masks.copy()
sm[1:-1] = (masks[:-2] + masks[1:-1] + masks[2:]) / 3
for i, f in enumerate(files):
    a = np.asarray(Image.open(f).convert('RGB')).astype(float)
    m = sm[i]
    if mode == 'ai':   # pull the edge slightly into the background to avoid white halo
        m = ndimage.grey_dilation(m, size=(5, 5))
    mk = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3 if mode in KEY else 2.2))).astype(float)[..., None] / 255
    o = a * (1 - mk) + plate * mk
    Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(f'{fd}/out/{os.path.basename(f)}')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', f'{fd}/out/%04d.png',
                '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'clips/{clip}_bg.mp4'], check=True)
print('done', clip, len(files))
