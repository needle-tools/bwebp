#!/usr/bin/env python3
"""Compare lossy animations at equal visual quality, by SSIMULACRA 2 on up to four frames of each.

usage: bench/films.py PATH_TO_bench/films LIST.txt FOLDER SETTING...
Settings are those of films.c with a name: "zenwebp, default=./rs.dylib:204". libwebp:4 is the reference.
"""
import collections, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

exe, listed, folder, *settings = sys.argv[1:]
names, settings = [s.split('=')[0] for s in settings], [s.split('=')[-1] for s in settings]
films = [l.split() for l in open(listed) if l.strip()]
QUALITIES = 30, 55, 75, 92
os.makedirs(folder, exist_ok=True)


def shown(frame):
    white = Image.new('RGBA', frame.size, 'white')
    white.alpha_composite(frame.convert('RGBA'))
    return white.convert('RGB')


def film(l):
    name, w, h, count, ms, path = l[0], *map(int, l[1:5]), l[5]
    at = sorted({round(k * (count - 1) / 3) for k in range(4)})
    source = np.memmap(path, np.uint8, 'r', shape=(count, h, w, 4))
    for k in at: shown(Image.fromarray(np.array(source[k]))).save(f'{folder}/{name}.{k}.png', compress_level=1)
    rows = []
    for q in QUALITIES:
        r = subprocess.run([exe, str(q), folder, *settings], input=' '.join(l) + '\n', stdout=subprocess.PIPE, text=True, check=True, env={**os.environ, 'GOMAXPROCS': '1'}).stdout.split()
        for s in range(len(settings)):
            us, size = r[4 + 2 * s], r[5 + 2 * s]
            f, scores = f'{folder}/{name}.{s}.{q}.webp', []
            if not size.endswith('!'):
                made = Image.open(f)
                ends = np.cumsum([(made.seek(i), made.load(), made.info.get('duration', ms))[2] for i in range(getattr(made, 'n_frames', 1))])
                for k in at:
                    made.seek(int(min(np.searchsorted(ends, k * ms, 'right'), len(ends) - 1)))
                    shown(made).save(f + '.png', compress_level=1)
                    scores.append(float(subprocess.run(['ssimulacra2', f'{folder}/{name}.{k}.png', f + '.png'], capture_output=True, text=True, check=True).stdout.split()[-1]))
                os.remove(f + '.png')
            os.remove(f)
            rows.append((name, s, q, float(us), int(size.rstrip('!')), float(np.mean(scores)) if scores else None))
    for k in at: os.remove(f'{folder}/{name}.{k}.png')
    return rows


if not os.path.exists(folder + '/scores.json'):
    with ThreadPoolExecutor(6) as pool: rows = [r for part in pool.map(film, films) for r in part]
    json.dump({'names': names, 'settings': settings, 'rows': rows}, open(folder + '/scores.json', 'w'))
kept = json.load(open(folder + '/scores.json'))
names, base = kept['names'], kept['settings'].index('libwebp:4')
curves = collections.defaultdict(list)
for name, s, q, us, size, score in kept['rows']:
    if score is not None: curves[name, s].append((score, math.log(size), math.log(us)))
print('setting', 'films', 'count', 'times as fast as libwebp:4', 'size at the same SSIMULACRA 2', sep='\t')
for s, label in enumerate(names):
    for kind in 'gif', 'scroll':
        sizes, mine, theirs = [], 0, 0
        for name in {n for n, _ in curves if n.startswith(kind)}:
            a, b = sorted(curves[name, s]), sorted(curves[name, base])
            if len(a) < 2 or max(a[0][0], b[0][0]) >= min(a[-1][0], b[-1][0]): continue
            at = np.linspace(max(a[0][0], b[0][0]), min(a[-1][0], b[-1][0]), 20)
            on = lambda c, k: np.interp(at, [p[0] for p in c], [p[k] for p in c])
            sizes.append((on(a, 1) - on(b, 1)).mean())
            mine, theirs = mine + np.exp(on(a, 2)).mean(), theirs + np.exp(on(b, 2)).mean()
        print(label, kind, len(sizes), *((f'{theirs / mine:.2f}', f'{100 * math.exp(np.mean(sizes)) - 100:+.1f}%') if sizes else ('', '')), sep='\t')
