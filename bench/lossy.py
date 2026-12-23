#!/usr/bin/env python3
"""Compare lossy files at equal visual quality, by SSIMULACRA 2.

Every encoder's files at four qualities give curves of size and time against score. Encoders are compared
where their curves overlap with that of the reference, libwebp:4. Needs dwebp and ssimulacra2.

usage: bench/lossy.py PATH_TO_bench/lossy PATHS.txt FOLDER SETTING...
Settings are those of lossy.c, optionally with a name: "zenwebp, default=./rs.dylib:204".
"""
import collections, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

exe, listed, folder, *settings = sys.argv[1:]
names, settings = [s.split('=')[0] for s in settings], [s.split('=')[-1] for s in settings]
paths = [p for p in open(listed).read().split('\n') if p]
workers = 6
os.makedirs(folder, exist_ok=True)


def part(k):
    r = subprocess.run([exe, str(k), str(workers), folder, *settings], input='\n'.join(paths) + '\n', stdout=subprocess.PIPE, text=True, check=True, env={**os.environ, 'GOMAXPROCS': '1'})
    return [l.split('\t') for l in r.stdout.splitlines()]


def score(row):
    i, s, q, ns, size = row
    f = f'{folder}/{i}.{s}.{q}.webp'
    if subprocess.run(['dwebp', '-quiet', f, '-o', f + '.png'], stderr=subprocess.DEVNULL).returncode:
        os.remove(f)
        return int(i), int(s), int(q), int(ns), int(size), None, None
    seen = subprocess.run(['ssimulacra2', f'{folder}/{i}.png', f + '.png'], capture_output=True, text=True, check=True).stdout.split()[-1]
    a, b = (np.asarray(Image.open(p).convert('RGB'), np.float32) for p in (f'{folder}/{i}.png', f + '.png'))
    os.remove(f), os.remove(f + '.png')
    return int(i), int(s), int(q), int(ns), int(size), float(seen), float(10 * np.log10(65025 / max(1e-6, ((a - b) ** 2).mean())))


if not os.path.exists(folder + '/scores.json'):
    with ThreadPoolExecutor(workers) as pool:
        rows = [r for p in pool.map(part, range(workers)) for r in p]
        rows = list(pool.map(score, rows))
    json.dump({'paths': paths, 'names': names, 'settings': settings, 'rows': rows}, open(folder + '/scores.json', 'w'))
    for i in range(len(paths)):
        if os.path.exists(f'{folder}/{i}.png'): os.remove(f'{folder}/{i}.png')
kept = json.load(open(folder + '/scores.json'))
names, settings, rows = kept['names'], kept['settings'], kept['rows']
broken = collections.Counter(r[1] for r in rows if r[5] is None)
rows = [r for r in rows if r[5] is not None]
base = settings.index('libwebp:4')


def against(measure):
    """Mean size and total time per setting against the reference, over the scores that both reach."""
    curves = collections.defaultdict(list)
    for r in rows: curves[r[0], r[1]].append((r[measure], math.log(r[4]), math.log(r[3])))
    out = {}
    for s in range(len(settings)):
        sizes, mine, theirs = [], 0, 0
        for i in {r[0] for r in rows}:
            a, b = sorted(curves[i, s]), sorted(curves[i, base])
            if len(a) < 2: continue
            low, high = max(a[0][0], b[0][0]), min(a[-1][0], b[-1][0])
            if low >= high: continue
            at = np.linspace(low, high, 20)
            on = lambda c, k: np.interp(at, [p[0] for p in c], [p[k] for p in c])
            sizes.append((on(a, 1) - on(b, 1)).mean())
            mine, theirs = mine + np.exp(on(a, 2)).mean(), theirs + np.exp(on(b, 2)).mean()
        out[s] = (100 * math.exp(np.mean(sizes)) - 100, theirs / mine, len(sizes)) if sizes else (math.nan, math.nan, 0)
    return out


seen, plain = against(5), against(6)
print('setting', 'pictures', 'times as fast as libwebp:4', 'size at the same SSIMULACRA 2', 'size at the same PSNR', 'files dwebp cannot read', sep='\t')
for s, name in enumerate(names): print(name, seen[s][2], f'{seen[s][1]:.2f}', f'{seen[s][0]:+.1f}%', f'{plain[s][0]:+.1f}%', broken[s], sep='\t')
