#!/usr/bin/env python3
"""Encode generated pictures with bwebp and check that libwebp's dwebp returns the same pixels.

usage: test/roundtrip.py PATH_TO_BWEBP
"""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

exe = os.path.abspath(sys.argv[1])


def picture(kind, w, h, r):
    n = w * h
    if kind == 'noise':
        return r.randbytes(n * 4)
    if kind.startswith('colours'):  # exactly around the limits of VP8L's palettes
        k = int(kind[7:])
        shades = [bytes((i * 7 % 256, i // 2, 255 - i % 256, 255 if i % 5 else i % 256)) for i in range(k)]
        return b''.join(shades[i % k if i < k else r.randrange(k) if i % 3 else i // 64 % k] for i in range(w * h))
    if kind == 'flat':
        return bytes([r.randrange(256) for _ in range(4)]) * n
    if kind == 'few':  # a handful of colours, some of them transparent
        colours = [r.randbytes(4) for _ in range(3)] + [bytes([9, 8, 7, 0])]
        return b''.join(r.choice(colours) for _ in range(n))
    if kind == 'smooth':
        return b''.join(bytes([(x * 3 + y) & 255, (x + y * 2) & 255, (x * y // 9 + r.randrange(3)) & 255, 255])
                        for y in range(h) for x in range(w))
    if kind == 'text':  # repeated marks on a flat background
        marks = [[r.choice([b'\xff\xff\xff\xff', b'\x10\x10\x10\xff', b'\x80\x82\x84\xff']) for _ in range(12)] for _ in range(6)]
        rows = []
        for _ in range(h):
            row = []
            while len(row) < w:
                row += r.choice(marks) if r.random() < .3 else [b'\xff\xff\xff\xff'] * r.randrange(1, 90)
            rows.append(b''.join(row[:w]))
        return b''.join(rows)
    if kind == 'mixed':  # blocks of one colour, then noise that rows picked from the picture may miss
        colours = [r.randbytes(4) for _ in range(5)]
        return b''.join(colours[(x // 5 + y // 7) % 5] if y * 3 < h or y % 8 < 5 else r.randbytes(4) for y in range(h) for x in range(w))
    # sparse: small changes on a transparent ground that still carries colour
    return b''.join(r.randbytes(3) + b'\xff' if r.random() < .05 else b'\x01\x02\x03\x00' for _ in range(n))


def check(job):
    kind, w, h, blend, effort, seed, folder = job
    name = f'{kind}-{w}x{h}-{"blend" if blend else "exact"}-{effort}-{seed}'
    raw = picture(kind, w, h, random.Random(seed))
    a, b = os.path.join(folder, name + '.rgba'), os.path.join(folder, name + '.webp')
    with open(a, 'wb') as f:
        f.write(raw)
    e = subprocess.run([exe, *(['--blend'] if blend else []), f'--effort={effort}', str(w), str(h), a, b], capture_output=True)
    if e.returncode or not os.path.exists(b):
        return f'{name}: encoder failed: {e.stderr.decode()[:200]}'
    d = subprocess.run(['dwebp', '-quiet', b, '-pam', '-o', '-'], capture_output=True)
    size = os.path.getsize(b)
    os.remove(a)
    os.remove(b)
    if d.returncode:
        return f'{name}: not decodable'
    got = d.stdout[-len(raw):]
    if blend:  # colour under fully transparent pixels may change
        raw, got = (b''.join(p if p[3] else b'\0\0\0\0' for p in (v[i:i + 4] for i in range(0, len(v), 4))) for v in (raw, got))
    if got != raw:
        return f'{name}: pixels differ'
    if size > w * h * 5 + 65536:
        return f'{name}: larger than the promised bound'


kinds = ['noise', 'flat', 'few', 'smooth', 'text', 'mixed', 'sparse']
sizes = [(w, h) for w in (1, 2, 3, 4, 5, 6, 7, 8, 9, 33) for h in (1, 2, 3, 5, 9, 33)]
sizes += [(64, 64), (65, 63), (300, 200), (257, 700), (16384, 2), (2, 16384), (16384, 1), (1, 16384)]
with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(6) as pool:
    jobs = [(k, w, h, b, e, w * 7 + h, folder) for k in kinds for w, h in sizes for b in (False, True) for e in (0, 0.5, 1, 2)]
    jobs += [(f'colours{k}', w, h, b, e, k, folder) for k in (1, 2, 3, 4, 5, 16, 17, 255, 256, 257)
             for w, h in ((33, 9), (300, 200), (1001, 600)) for b in (False, True) for e in (0, 0.5, 1, 2)]
    bad = [x for x in pool.map(check, jobs) if x]
print('\n'.join(bad[:20]))
print(f'{len(jobs) - len(bad)} of {len(jobs)} round trips match')
sys.exit(bool(bad))
