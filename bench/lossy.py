#!/usr/bin/env python3
"""Compare lossy files at equal visual quality, by SSIMULACRA 2.

For every picture, libwebp's sizes at six qualities give a curve of size against score. Every bwebp file
is compared with the size on that curve at the same score. Needs dwebp and ssimulacra2.

usage: bench/lossy.py PATH_TO_bench/lossy PATHS.txt FOLDER
"""
import collections, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

exe, listed, folder = sys.argv[1:4]
paths = open(listed).read().split('\n')
paths = [p for p in paths if p]
text = '\n'.join(paths) + '\n'
workers = 6
os.makedirs(folder, exist_ok=True)


def part(k):
    r = subprocess.run([exe, str(k), str(workers), folder], input=text, capture_output=True, text=True, check=True)
    return [l.split('\t') for l in r.stdout.splitlines()]


def score(row):
    i, who, q, ns, size = row
    f = f'{folder}/{i}.{who}.{q}.webp'
    subprocess.run(['dwebp', '-quiet', f, '-o', f + '.png'], check=True)
    s = subprocess.run(['ssimulacra2', f'{folder}/{i}.png', f + '.png'], capture_output=True, text=True, check=True)
    os.remove(f), os.remove(f + '.png')
    return int(i), who, int(q), int(ns), int(size), float(s.stdout.split()[-1])


with ThreadPoolExecutor(workers) as pool:
    rows = [r for p in pool.map(part, range(workers)) for r in p]
    rows = list(pool.map(score, rows))
json.dump({'paths': paths, 'rows': rows}, open(folder + '/scores.json', 'w'))
for i in range(len(paths)):
    if os.path.exists(f'{folder}/{i}.png'):
        os.remove(f'{folder}/{i}.png')

curves, spent = collections.defaultdict(list), collections.Counter()
for i, who, q, ns, size, s in rows:
    curves[i, who].append((s, math.log(size)))
    if q == 75:
        spent[who] += ns
kinds = lambda i: (paths[i].split('/')[-2], 'ALL')
for ref in ('libwebp0', 'libwebp4', 'libwebp6'):
    print(f'size against {ref} at the same score')
    sums, out = collections.defaultdict(list), 0
    for i, who, q, ns, size, s in rows:
        c = sorted(curves[i, ref])
        if not who.startswith('bwebp'):
            continue
        if not c[0][0] <= s <= c[-1][0]:
            out += 1
            continue
        for k in kinds(i):
            sums[k, who].append(math.log(size) - np.interp(s, [a for a, _ in c], [b for _, b in c]))
    for k in sorted({k for k, _ in sums}, key=lambda k: (k == 'ALL', k)):
        print(f'  {k:16}', '  '.join(f'{w} {100 * math.exp(np.mean(sums[k, w])) - 100:+5.1f}%' for w in ('bwebp0', 'bwebp1', 'bwebp2')))
    print(f'  ({out} files outside the curve left out)')
print('processor time at quality 75:', ', '.join(f'{w} {n / 1e9:.1f} s' for w, n in sorted(spent.items())))
