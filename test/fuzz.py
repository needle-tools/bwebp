#!/usr/bin/env python3
"""Damage WebP files and decode them. Every one must be decoded or refused, without crashing or hanging.

usage: test/fuzz.py PATH_TO_BWEBP DIR [COUNT]
"""
import glob, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

exe, folder, count = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2000
files = [f for f in sorted(glob.glob(os.path.join(folder, '*.webp'))) if os.path.getsize(f) < 100000]


def one(i):
    r = random.Random(i)
    data = bytearray(open(files[i % len(files)], 'rb').read())
    for _ in range(r.choice((1, 3, 20))):
        # Mostly near the start, where the headers and codes are.
        at = r.randrange(12, min(len(data), r.choice((40, 300, 10**9))))
        data[at] = r.randrange(256)
    if r.random() < 0.3:
        data = data[:r.randrange(12, len(data))]
    path = os.path.join(d, f'{i}.webp')
    with open(path, 'wb') as f:
        f.write(data)
    try:
        p = subprocess.run([exe, 'decode', path, path + '.rgba'], capture_output=True, text=True, timeout=20)
        ok = p.returncode == 0 or 'failure' in p.stderr
        why = p.stderr[:200]
    except subprocess.TimeoutExpired:
        ok, why = False, 'took too long'
    if os.path.exists(path + '.rgba'):
        os.remove(path + '.rgba')
    if ok:
        os.remove(path)
        return None
    return f'{i} ({os.path.basename(files[i % len(files)])}): {why}'


with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(6) as pool:
    bad = [b for b in pool.map(one, range(count)) if b]
print('\n'.join(bad[:12]))
print(f'{count - len(bad)} of {count} damaged files handled')
sys.exit(bool(bad))
