#!/usr/bin/env python3
"""Decode every WebP in a folder and expect the pixels libwebp makes of it: dwebp for stills, Pillow
for animations. Files libwebp refuses must be refused too, not crash.

usage: test/decode.py PATH_TO_BWEBP DIR
"""
import glob, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

exe, folder = os.path.abspath(sys.argv[1]), sys.argv[2]


def wanted(path):
    d = subprocess.run(['dwebp', '-quiet', path, '-pam', '-o', '-'], capture_output=True)
    m = re.match(rb'P7\nWIDTH (\d+)\nHEIGHT (\d+)\nDEPTH 4\n.*?ENDHDR\n', d.stdout, re.S)
    if d.returncode == 0 and m:
        return d.stdout[m.end():]
    try:
        im = Image.open(path)
        out = b''
        for i in range(im.n_frames):
            im.seek(i)
            out += im.convert('RGBA').tobytes()
        return out if im.is_animated else None
    except Exception:
        return None


def check(path):
    with tempfile.TemporaryDirectory() as d:
        to = os.path.join(d, 'x.rgba')
        r = subprocess.run([exe, 'decode', path, to], capture_output=True, text=True)
        got = open(to, 'rb').read() if r.returncode == 0 and os.path.exists(to) else None
    want = wanted(path)
    if got == want:
        return None
    name = os.path.basename(path)
    if got is None or want is None:
        return f'{name}: {"refused" if got is None else "read"}, unlike libwebp: {r.stderr[:160].strip()}'
    if len(got) != len(want):
        return f'{name}: {len(got)} bytes, not {len(want)}'
    off = [i for i in range(0, len(got), 4) if got[i:i + 4] != want[i:i + 4]]
    return f'{name}: {len(off)} pixels of {len(got) // 4} differ, first at {off[0] // 4}: {tuple(got[off[0]:off[0] + 4])}, not {tuple(want[off[0]:off[0] + 4])}'


files = sorted(glob.glob(os.path.join(folder, '*.webp')))
with ThreadPoolExecutor(6) as pool:
    wrong = [w for w in pool.map(check, files) if w]
print('\n'.join(wrong[:40]))
print(f'{len(files) - len(wrong)} of {len(files)} files decode like libwebp')
sys.exit(bool(wrong))
