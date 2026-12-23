#!/usr/bin/env python3
"""Encode lossy stills and animations of many sizes and check what decoders make of them.

Lossy: dwebp and FFmpeg must agree with each other, alpha must survive exactly, and the picture must
be about as close to the original as cwebp's, which it isn't if the encoder and decoders disagree
about a prediction.
Animations: every frame must come back, exactly for lossless ones.

usage: test/lossy.py PATH_TO_BWEBP
"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

exe = os.path.abspath(sys.argv[1])


def scene(kind, w, h, rng):
    y, x = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    if kind == 'smooth':
        a[..., 0], a[..., 1], a[..., 2] = 40 + 170 * x / max(w, 1), 60 + 150 * y / max(h, 1), 128
    elif kind == 'waves':
        for c in range(3):
            a[..., c] = 128 + 90 * np.sin(x / 9 + c) * np.cos(y / 7)
    elif kind == 'noise':
        a[..., :3] = rng.integers(0, 256, (h, w, 1))
    elif kind == 'alpha':
        a[..., 0], a[..., 1], a[..., 2] = 200, 90 + 80 * x / w, 60
        r = np.hypot(x - w / 2, y - h / 2) / (min(w, h) / 2 + 1)
        a[..., 3] = np.clip(255 * (1.2 - r) * 3, 0, 255)
        a[a[..., 3] == 0] = 0
    return a


def run(*args):
    r = subprocess.run([exe, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[:200])


def info(path):
    r = subprocess.run(['webpinfo', path], capture_output=True, text=True)
    if r.returncode or 'No error detected' not in r.stdout:
        raise RuntimeError('webpinfo: ' + (r.stdout + r.stderr).strip()[:200])


def dwebp(path):
    d = subprocess.run(['dwebp', '-quiet', '-nofancy', path, '-pam', '-o', '-'], capture_output=True).stdout
    m = re.match(rb'P7\nWIDTH (\d+)\nHEIGHT (\d+)\nDEPTH 4\n.*?ENDHDR\n', d, re.S)
    return np.frombuffer(d[m.end():], np.uint8).reshape(int(m[2]), int(m[1]), 4)


def planes(path, tool):
    if tool == 'dwebp':
        return subprocess.run(['dwebp', '-quiet', path, '-yuv', '-o', '-'], capture_output=True).stdout
    return subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-'], capture_output=True).stdout


def off(got, want, seen):
    return np.sqrt(((got[seen][:, :3].astype(float) - want[seen][:, :3]) ** 2).mean())


def still(job):
    folder, kind, w, h, q, effort = job
    name = os.path.join(folder, f'{kind}.{w}x{h}.{q}.{effort}')
    a = scene(kind, w, h, np.random.default_rng(w * 1000 + h))
    a.tofile(name + '.rgba')
    try:
        run(f'--quality={q}', f'--effort={effort}', w, h, name + '.rgba', name + '.webp')
        info(name + '.webp')
        got = dwebp(name + '.webp')
        if got.shape != a.shape:
            return f'{name}: size {got.shape}'
        if (got[..., 3] != a[..., 3]).any():
            return f'{name}: alpha differs'
        if planes(name + '.webp', 'dwebp') != planes(name + '.webp', 'ffmpeg'):
            return f'{name}: dwebp and FFmpeg disagree'
        seen = a[..., 3] == 255
        if seen.any() and kind != 'noise':
            error = off(got, a, seen)
            pam = b'P7\nWIDTH %d\nHEIGHT %d\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n' % (w, h) + a.tobytes()
            subprocess.run(['cwebp', '-quiet', '-q', str(q), '-o', name + '.lib.webp', '--', '-'], input=pam, check=True)
            other = off(dwebp(name + '.lib.webp'), a, seen)
            if error > other * 1.3 + 1.5:
                return f'{name}: off by {error:.1f}, cwebp by {other:.1f}'
    except Exception as e:
        return f'{name}: {e}'
    finally:
        for end in ('.rgba', '.webp', '.lib.webp'):
            if os.path.exists(name + end):
                os.remove(name + end)


def moving(job):
    folder, kind, w, h, q, effort = job
    name = os.path.join(folder, f'anim.{kind}.{w}x{h}.{q}.{effort}')
    rng = np.random.default_rng(w + h)
    frames = [scene('alpha' if kind == 'fade' else 'waves', w, h, rng)]
    for i in range(1, 7):
        f = frames[-1].copy()
        if i == 3:
            pass  # A frame in which nothing happens.
        elif kind == 'fade':
            f[..., 3] = f[..., 3] // 2 * (np.arange(w) % 5 != i % 5)
            f[f[..., 3] == 0] = 0
        else:
            x, y = rng.integers(0, w), rng.integers(0, h)
            f[y:y + h // 3 + 1, x:x + w // 3 + 1, :3] = rng.integers(0, 256, 3)
        frames.append(f)
    np.stack(frames).tofile(name + '.rgba')
    try:
        run(*([] if q > 100 else [f'--quality={q}']), f'--effort={effort}', '--frames=7', '--ms=40', w, h, name + '.rgba', name + '.webp')
        info(name + '.webp')
        im = Image.open(name + '.webp')
        at, times = 0, []
        for i in range(im.n_frames):
            im.seek(i)
            got = np.asarray(im.convert('RGBA')).astype(int)
            times.append(im.info['duration'])
            want = frames[at].astype(int)
            at += times[-1] // 40
            if (got[..., 3] != want[..., 3]).any():
                return f'{name}: alpha of frame {i} differs'
            seen = want[..., 3] > 0
            if q > 100 and (got != want)[seen].any():
                return f'{name}: frame {i} differs'
            # Halved chroma alone puts tiny pictures far off.
            if q <= 100 and kind != 'fade' and min(w, h) > 7 and off(got, want, seen) > 14:
                return f'{name}: frame {i} is off by {off(got, want, seen):.1f}'
        if sum(times) != 280:
            return f'{name}: lasts {sum(times)} ms'
    except Exception as e:
        return f'{name}: {e}'
    finally:
        for end in ('.rgba', '.webp', '.lib.webp'):
            if os.path.exists(name + end):
                os.remove(name + end)


SIZES = [(1, 1), (2, 3), (15, 17), (16, 16), (17, 15), (33, 8), (64, 64), (100, 75), (257, 31), (320, 240)]
with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(6) as pool:
    stills = [(folder, k, w, h, q, e) for k in ('smooth', 'waves', 'noise', 'alpha') for w, h in SIZES for q in (10, 75, 100) for e in (0, 1, 2)]
    films = [(folder, k, w, h, q, e) for k in ('boxes', 'fade') for w, h in SIZES for q in (90, 101) for e in (0, 1, 2)]
    wrong = [r for r in [*pool.map(still, stills), *pool.map(moving, films)] if r]
print('\n'.join(os.path.basename(r) for r in wrong[:30]))
print(f'{len(stills) + len(films) - len(wrong)} of {len(stills) + len(films)} pass')
sys.exit(bool(wrong))
