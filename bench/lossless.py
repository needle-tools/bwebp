#!/usr/bin/env python3
"""Sum up what bench/lossless prints, by kind of picture. usage: bench/lossless.py RESULTS.tsv..."""
import collections, sys

NAMES = ['bwebp 0', 'bwebp 1', 'bwebp 2', 'libwebp m0 q0', 'libwebp m2 q55', 'libwebp m4 q75', 'libwebp m6 q100']
rows = [l.rstrip('\n').split('\t') for f in sys.argv[1:] for l in open(f)]
kinds = collections.defaultdict(list)
for r in rows:
    v = [int(x or 0) for x in r[1:]] + [0] * 16
    for k in (r[0].split('/')[-2], 'ALL'):
        kinds[k].append((v[0] * v[1], [(v[2 + i * 2], v[3 + i * 2]) for i in range(7)]))


def line(name, v):
    ref = sum(r[1][5][1] for r in v)
    print(f'{name:16}{len(v):5} {sum(r[0] for r in v) / 1e6:7.0f} MP', end='')
    for i in range(6):
        print(f' | {sum(r[1][i][0] for r in v) / 1e9:7.2f} s {100 * sum(r[1][i][1] for r in v) / ref:6.1f}%', end='')
    print()


print(' ' * 32 + ''.join(f' | {n:17}' for n in NAMES[:6]) + '   (size against libwebp m4 q75, its default)')
for k in sorted(kinds, key=lambda k: (k == 'ALL', k)):
    line(k, kinds[k])
for a, b in ((0, 3), (1, 4), (1, 5), (2, 5)):
    v = kinds['ALL']
    print(f'{NAMES[a]} against {NAMES[b]}: faster on {sum(r[1][a][0] < r[1][b][0] for r in v)}, smaller on {sum(r[1][a][1] < r[1][b][1] for r in v)}, larger on {sum(r[1][a][1] > r[1][b][1] for r in v)} of {len(v)}')
s = [r for r in kinds['ALL'] if r[1][6][1]]
print(f'{len(s)} pictures at full effort:', ', '.join(f'{NAMES[i]} {sum(r[1][i][0] for r in s) / 1e9:.1f} s {sum(r[1][i][1] for r in s) / 1e6:.2f} MB' for i in (2, 5, 6)))
