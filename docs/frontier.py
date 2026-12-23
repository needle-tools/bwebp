#!/usr/bin/env python3
"""Draw docs/frontier.tsv, every encoder's settings by speed and file size. usage: docs/frontier.py [RESULTS...]

With the output files of bench/frontier.c it writes docs/frontier.tsv from them first. They must hold the settings below, in this order.
"""
import collections, csv, math, os, sys
from versus import THEMES, W, here, line, save, text

SETTINGS = [('bwebp', 'fastest'), ('bwebp', 'default'), ('bwebp', 'smallest'), ('image', ''), ('libwebp', '-m 0 -q 0'), ('libwebp', '-m 0'), ('libwebp', '-m 1'), ('libwebp', '-m 2'),
            ('libwebp', '-m 3'), ('libwebp', 'default'), ('libwebp', '-m 5'), ('libwebp', '-m 6'), ('libwebp', '-m 6 -q 100')]
NAMES = {'bwebp': 'bwebp', 'image': 'Blood’s image package', 'libwebp': 'libwebp'}
KINDS = {'Icons': 'icon_', 'Games': 'screenshot_game', 'Textures': 'textures_', 'Photos': 'photo_'}
BASE = SETTINGS.index(('libwebp', 'default'))

if sys.argv[1:]:
    with open(here + '/frontier.tsv', 'w') as f:
        f.write('kind\tpicture\tpixels\t' + '\t'.join(f'{a} {b}'.strip() + unit for a, b in SETTINGS for unit in (' us', ' bytes')) + '\n')
        for r in sorted(l.rstrip('\n').split('\t') for p in sys.argv[1:] for l in open(p)):
            assert len(r) == 2 + 2 * len(SETTINGS), r[0]
            f.write('\t'.join(r[0].split('/')[-2:] + r[1:]) + '\n')

rows = [r for r in csv.reader(open(here + '/frontier.tsv'), delimiter='\t')][1:]


def points(these):
    """Megapixels a second and size against libwebp's default for every setting, over all pictures together."""
    total = [sum(float(r[k]) for r in these) for k in range(2, 3 + 2 * len(SETTINGS))]
    base = total[2 + 2 * BASE]
    return [(total[0] / total[1 + 2 * k], 100 * total[2 + 2 * k] / base) for k in range(len(SETTINGS))]


def frontier(all): return sorted(p for p in all if not any(q != p and q[0] >= p[0] and q[1] <= p[1] for q in all))


def chart(t, these, box, small):
    left, top, width, height = box
    colours = {'bwebp': t['ours'], 'image': t['theirs'], 'libwebp': t['soft']}
    all = points(these)
    low, high = min(0.1, 0.9 * min(p[0] for p in all)), max(200, 1.3 * max(p[0] for p in all))
    best, worst = min(p[1] for p in all) - 3, max(p[1] for p in all) + 5
    x = lambda v: left + width * math.log(v / low) / math.log(high / low)
    y = lambda v: top + height * (v - best) / (worst - best)
    out = []
    for v in (0.1, 1, 10, 100): out += [line(x(v), top, x(v), top + height, t['grid']), text(x(v), top + height + 16, f'{v:g}', t['soft'], 11, 'middle')]
    step = 10 if worst - best < 70 else 25
    for v in range(math.ceil(best / step) * step, int(worst) + 1, step): out += [line(left, y(v), left + width, y(v), t['grid']), text(left - 8, y(v) + 4, f'{v}%', t['soft'], 11, 'end')]
    edge = frontier(all)
    out.append('<polyline points="' + ' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b in edge) + f'" fill="none" stroke="{t["grid"]}" stroke-width="{9 if small else 14}" stroke-linejoin="round" stroke-linecap="round"/>')
    for who in ('libwebp', 'image', 'bwebp'):
        mine = [(p, s[1]) for p, s in zip(all, SETTINGS) if s[0] == who]
        if len(mine) > 1: out.append('<polyline points="' + ' '.join(f'{x(a):.1f},{y(b):.1f}' for (a, b), _ in sorted(mine)) + f'" fill="none" stroke="{colours[who]}" stroke-width="2" stroke-linejoin="round"/>')
        for (a, b), name in mine:
            out.append(f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="{4 if small else 6}" fill="{colours[who]}" stroke="{t["back"]}" stroke-width="2"/>')
            if small or (who == 'libwebp' and name in ('-m 1', '-m 2', '-m 3', '-m 5')): continue
            if who == 'libwebp': out.append(text(x(a) + (0 if a < 0.3 else -8), y(b) + 20, name, t['soft'], 11, 'start' if a < 0.3 else 'end'))
            else: out.append(text(x(a) + (0 if who == 'image' else 11), y(b) + (20 if who == 'image' else -8), name or NAMES[who], t['ink'], 12, 'middle' if who == 'image' else 'start', 600))
    return out


def legend(t, x, y):
    out = []
    for name, colour, wide in (('bwebp', t['ours'], 62), ('Blood’s image package', t['theirs'], 152), ('libwebp', t['soft'], 0)):
        out += [f'<circle cx="{x}" cy="{y - 4}" r="5" fill="{colour}"/>', text(x + 10, y, name, t['soft'])]
        x += wide + 10
    return out


def whole(t):
    return [text(16, 26, 'Lossless: speed against file size, one dot per setting', t['ink'], 14, weight=600), text(16, 46, f'{len(rows)} pictures, one thread, top right is best. The wide band joins the settings nothing else beats.', t['soft']), *legend(t, W - 305, 26),
            *chart(t, rows, (64, 66, W - 64 - 96, 340), False), text(64 + (W - 160) / 2, 444, 'megapixels a second, each line is 10× the one before', t['soft'], 11, 'middle'),
            text(64, 462, 'File size against libwebp’s default, smaller is higher up.', t['soft'], 11)]


def by_kind(t):
    out = [text(16, 26, 'The same by kind of picture', t['ink'], 14, weight=600), *legend(t, W - 305, 26)]
    for i, (name, start) in enumerate(KINDS.items()):
        these = [r for r in rows if r[0].startswith(start)]
        left, top = 64 + (i % 2) * 410, 74 + (i // 2) * 236
        out += [text(left, top - 12, f'{name} <tspan fill="{t["soft"]}" font-weight="400">({len(these)})</tspan>', t['ink'], 12, weight=600), *chart(t, these, (left, top, 340, 170), True)]
    return out + [text(W / 2, 74 + 236 * 2 - 22, 'megapixels a second', t['soft'], 11, 'middle')]


if __name__ == '__main__':
    for s, p in zip(SETTINGS, points(rows)): print(f'{s[0]:8} {s[1]:12} {p[0]:7.2f} MP/s {p[1]:6.1f}%', '*' if p in frontier(points(rows)) else '')
    save('frontier', 474, 'Speed and file size of every lossless setting of bwebp, the image package and libwebp', whole)
    save('frontier-kinds', 530, 'Speed and file size of every lossless setting, by kind of picture', by_kind)
