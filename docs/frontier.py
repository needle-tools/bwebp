#!/usr/bin/env python3
"""Draw docs/frontier.tsv, every encoder's lossless settings by speed and file size. usage: docs/frontier.py [RESULTS]

RESULTS is a folder with what bench/frontier.c printed for each of the GROUPS below, as GROUP.PART.tsv. With it
docs/frontier.tsv is written first, from the images that every group has.
"""
import csv, glob, math, statistics, sys
from versus import THEMES, W, here, line, save, text

# Encoder, setting, and the name to show for the setting.
GROUPS = {
    'a': [('bwebp', '0', 'fastest'), ('bwebp', '0.5', 'fast'), ('bwebp', '1', 'default'), ('bwebp', '2', 'smallest'), ('image', '', ''), ('libwebp', '-m 0 -q 0', '-m 0 -q 0'), ('libwebp', '-m 0', '-m 0'),
          ('libwebp', '-m 4', 'default'), ('libwebp', '-m 6', '-m 6'), ('image-webp', '', ''), ('zenwebp', '0', ''), ('zenwebp', '4', ''), ('webp-rust', '0', ''), ('webp-rust', '6', ''), ('oxideav-webp', '0', ''), ('oxideav-webp', '4', '')],
    'b': [None, ('nativewebp', '0', ''), ('nativewebp', '4', ''), ('go-webp', '0', ''), ('go-webp', '6', ''), ('akazwz/webp', 'fastest', ''), ('akazwz/webp', 'default', ''), ('webp-go-pure', '0', ''), ('webp-go-pure', '6', '')],
    'c': [None, ('ImageSharp', '0', ''), ('ImageSharp', '4', '')],
    'd': [None, ('libwebp', '-m 6 -q 100', '-m 6 -q 100')],
}
NAMES = {'bwebp': 'bwebp', 'image': 'Blood’s image package', 'libwebp': 'libwebp'}
MAIN = tuple(NAMES)
LANGUAGES = {'bwebp': 'bwebp (Blood)', 'image': 'Blood', 'libwebp': 'C', 'rust': 'Rust', 'go': 'Go', 'cs': 'C#'}
WRITTEN = {'image-webp': 'rust', 'zenwebp': 'rust', 'webp-rust': 'rust', 'oxideav-webp': 'rust', 'nativewebp': 'go', 'go-webp': 'go', 'akazwz/webp': 'go', 'webp-go-pure': 'go', 'ImageSharp': 'cs'}
MORE = {'light': dict(rust='#00977c', go='#8a5cd6', cs='#c2408f'), 'dark': dict(rust='#00a888', go='#9b72e0', cs='#d0559f')}
KINDS = {'Icons and emoji': ('icon_', 'emoji_'), 'Screenshots and games': ('screenshot_', 'app_screens'), 'Textures': ('textures_',), 'Photos': ('photo', 'greys_large')}
NAMED = 'megapixels per second (log scale)'

if sys.argv[1:]:
    found, groups = {}, [g for g in GROUPS if glob.glob(f'{sys.argv[1]}/{g}.*.tsv')]
    for g in groups:
        for path in glob.glob(f'{sys.argv[1]}/{g}.*.tsv'):
            for r in open(path):
                r = r.rstrip('\n').split('\t')
                if len(r) == 2 + 2 * len(GROUPS[g]): found.setdefault('\t'.join(r[0].split('/')[-2:] + r[1:2]), {})[g] = [v for k, s in enumerate(GROUPS[g]) if s for v in r[2 + 2 * k:4 + 2 * k]]
    with open(here + '/frontier.tsv', 'w') as f:
        f.write('kind\tpicture\tpixels\t' + '\t'.join(f'{s[0]}|{s[1]}|{s[2]}|{unit}' for g in groups for s in GROUPS[g] if s for unit in ('us', 'bytes')) + '\n')
        for name in sorted(found):
            if len(found[name]) == len(groups): f.write('\t'.join([name] + [v for g in groups for v in found[name][g]]) + '\n')

rows = list(csv.reader(open(here + '/frontier.tsv'), delimiter='\t'))
SETTINGS = [tuple(h.split('|')[:3]) for h in rows[0][3::2]]
rows = rows[1:]
lost = [sum(r[4 + 2 * k][-1] in '!~' for r in rows) for k in range(len(SETTINGS))]
broken = [sum(r[4 + 2 * k][-1] == '!' or r[4 + 2 * k] == '0' for r in rows) for k in range(len(SETTINGS))]
rows = [[c.rstrip('!~') if i > 3 else c for i, c in enumerate(r)] for r in rows]
BASE = SETTINGS.index(('libwebp', '-m 4', 'default'))


def colour(t, who): return {'bwebp': t['ours'], 'image': t['theirs'], 'libwebp': t['soft']}.get(who) or MORE['light' if t is THEMES['light'] else 'dark'][WRITTEN[who]]


def ratios(these, k):
    """Every image's size at setting `k` against libwebp's default, in percent, smallest first."""
    return sorted(100 * float(r[4 + 2 * k]) / float(r[4 + 2 * BASE]) for r in these if r[4 + 2 * k] != '0')


def speeds(these, k): return sorted(float(r[2]) / float(r[3 + 2 * k]) for r in these)


def typical(values):
    """The geometric mean, and one geometric standard deviation below and above it: these are ratios, where twice and half are equally far."""
    logs = [math.log(v) for v in values]
    middle, off = statistics.mean(logs), statistics.stdev(logs)
    return math.exp(middle - off), math.exp(middle), math.exp(middle + off)


def at(ordered, share): return ordered[round(share * (len(ordered) - 1))]


def chart(t, these, box, who, ranges=False, small=False, most=None):
    """A dot is the typical image's speed and size; the thin lines through it are one standard deviation, both ways."""
    left, top, width, height = box
    all = [(typical(speeds(these, k)), typical(ratios(these, k)), s[0], s[2]) for k, s in enumerate(SETTINGS) if s[0] in who]
    low, high = (0.8 * min(a[0] for a, *_ in all), 1.25 * max(a[2] for a, *_ in all)) if ranges else (0.7 * min(a[1] for a, *_ in all), 1.6 * max(a[1] for a, *_ in all))
    most = most or 25 * math.ceil(1.04 * max(b[2 if ranges else 1] for _, b, *_ in all) / 25)
    least = min(75, 25 * math.floor(min(b[0 if ranges else 1] for _, b, *_ in all) / 25))
    x = lambda v: left + width * math.log(v / low) / math.log(high / low)
    y = lambda v: top + height * (v - least) / (most - least)  # the smallest files are at the top
    out = [line(left, top + height, left + width, top + height, t['soft'])]
    for v in (0.01, 0.1, 1, 10, 100, 1000):
        if low <= v <= high: out += [line(x(v), top, x(v), top + height, t['grid']), text(x(v), top + height + 16, f'{v:g}', t['soft'], 11, 'middle')]
    for v in range(least, int(most) + 1, 25):
        if v % 50 and v != least and (small or most > 200): continue
        out += [line(left, y(v), left + width, y(v), t['soft'] if v == 100 else t['grid'], ' stroke-dasharray="4 4"' if v == 100 else ''), text(left - 8, y(v) + 4, f'{v}%', t['soft'], 11, 'end')]
    if ranges:
        for (a0, a, a1), (b0, b, b1), name, _ in all:
            for one in ((x(a0), y(b), x(a1), y(b)), (x(a), y(b0), x(a), y(b1)), *((x(v), y(b) - 5, x(v), y(b) + 5) for v in (a0, a1)), *((x(a) - 5, y(v), x(a) + 5, y(v)) for v in (b0, b1))):
                out.append(line(*one, colour(t, name), ' stroke-width="1"'))
    for name in sorted(who, key=lambda w: ('bwebp', 'image', 'libwebp').index(w) if w in MAIN else 9, reverse=True):
        mine = sorted((a[1], b[1], shown) for a, b, w, shown in all if w == name)
        if len(mine) > 1: out.append('<polyline points="' + ' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b, _ in mine) + f'" fill="none" stroke="{colour(t, name)}" stroke-width="{2.5 if name == "bwebp" else 2 if len(who) == 3 else 1.5}" stroke-linejoin="round"/>')
        for a, b, _ in mine: out.append(f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="{4 if small else 6 if len(who) == 3 or name == "bwebp" else 5}" fill="{colour(t, name)}" stroke="{t["back"]}" stroke-width="2"/>')
    return out, x, y, all


def label(t, x, y, all, ranges):
    """The settings' names: ours above the dots, the others' below, where there is nothing else."""
    out = []
    for (_, a, _), (_, b, _), who, name in all:
        ours = who == 'bwebp'
        right, down, side = (0, -13, 'middle') if ours else {'-m 6': (-8, 18, 'end'), '-m 0': (-9, 16, 'end'), 'default': (-7, 18, 'end'), '-m 6 -q 100': (0, -12, 'middle')}.get(name, (8, 18, 'start'))
        if ranges and down < 0: right, down, side = 7, -7, 'start'  # beside the lines
        out.append(text(x(a) + right, y(b) + down, name or 'Blood’s', t['ink' if who != 'libwebp' else 'soft'], 12 if who != 'libwebp' else 11, side, 600 if who != 'libwebp' else 400))
    return out


def legend(t, x, y):
    out = []
    for name, wide in (('bwebp', 62), ('image', 152), ('libwebp', 0)):
        out += [f'<circle cx="{x}" cy="{y - 4}" r="5" fill="{colour(t, name)}"/>', text(x + 10, y, NAMES[name], t['soft'])]
        x += wide + 10
    return out


def under(t, y): return [text(64 + (W - 104) / 2, y, NAMED, t['soft'], 11, 'middle')]


def whole(ranges):
    def make(t):
        parts, x, y, all = chart(t, rows, (64, 66, W - 104, 340), MAIN, ranges)
        what = 'the average image, with one standard deviation both ways' if ranges else 'the average image'
        return [text(16, 26, 'Lossless encoding: speed and file size', t['ink'], 14, weight=600), text(16, 46, f'File size against libwebp’s default. Every dot is {what}. {len(rows):,} images, one thread.', t['soft']), *legend(t, W - 305, 26), *parts, *label(t, x, y, all, ranges), *under(t, 444)]
    return make


def everyone(t):
    who = tuple(dict.fromkeys(s[0] for s in SETTINGS))
    parts, x, y, all = chart(t, rows, (64, 92, W - 104, 380), who)
    out = [text(16, 26, 'Lossless encoding: speed and file size, all encoders', t['ink'], 14, weight=600), text(16, 46, f'File size against libwebp’s default. Every dot is one setting’s average image. {len(rows):,} images, one thread.', t['soft'])]
    a = 64
    for k, name in LANGUAGES.items():
        c = colour(t, k) if k in MAIN else MORE['light' if t is THEMES['light'] else 'dark'][k]
        out += [f'<circle cx="{a}" cy="68" r="5" fill="{c}"/>', text(a + 10, 72, name, t['soft'])]
        a += 34 + 7 * len(name)
    out += parts
    taken = []
    for name in sorted(who, key=lambda w: w != 'bwebp'):
        mine = [(a[1], b[1]) for a, b, w, _ in all if w == name]
        a, b = max(mine)  # beside the quickest setting
        wide, best = 6.4 * len(NAMES.get(name, name)), None
        for right, down, side in ((9, 4, 'start'), (0, -11, 'middle'), (0, 20, 'middle'), (-9, 4, 'end'), (9, -12, 'start'), (9, 20, 'start'), (-9, -12, 'end'), (-9, 20, 'end'), (0, -26, 'middle'), (0, 36, 'middle')):
            px, py = x(a) + right, y(b) + down
            l = px - (0 if side == 'start' else wide / 2 if side == 'middle' else wide)
            hits = sum(l < x(c[1]) + 7 and l + wide > x(c[1]) - 7 and py - 11 < y(d[1]) + 7 and py + 3 > y(d[1]) - 7 for c, d, *_ in all) + 2 * sum(l < q[1] and l + wide > q[0] and py - 12 < q[3] and py + 3 > q[2] for q in taken) + 9 * (l + wide > W - 6)
            if best is None or hits < best[0]: best = (hits, px, py, side, (l, l + wide, py - 11, py + 3))
        taken.append(best[4])
        out.append(text(best[1], best[2], NAMES.get(name, name), t['ink'], 13 if name == 'bwebp' else 11, best[3], 600 if name == 'bwebp' else 400))
    return out + under(t, 510)


def spread(t, title, below, measure, ticks, low, high, value):
    """Every image as a dot, with the smallest, largest, median and mean, on a scale where every step is a factor."""
    left, right, top, step = 210, 60, 84, 36
    x = lambda v: left + (W - left - right) * math.log(v / low) / math.log(high / low)
    shown = [k for k, s in enumerate(SETTINGS) if s[0] in MAIN and not (k == BASE and measure is ratios)]
    end = top + step * len(shown)
    out = [text(16, 26, title, t['ink'], 14, weight=600), text(16, 46, f'{len(rows)} images, {below}, log scale', t['soft'])]
    for v, name in ticks:
        base = measure is ratios and v == 100
        out += [line(x(v), top - 16, x(v), end - 14, t['soft'] if base else t['grid'], ' stroke-width="1.5" stroke-dasharray="5 4"' if base else ''), text(x(v), end + 4, name, t['soft'], 11, 'middle')]
    for i, k in enumerate(shown):
        who, _, name = SETTINGS[k]
        v, y, c = measure(rows, k), top + step * i, colour(t, who)
        middle, mean = statistics.median(v), statistics.mean(v)
        out += [text(left - 24, y + 4, f'{NAMES[who]} <tspan font-weight="600">{name}</tspan>', t['ink'], 12, 'end'), line(x(v[0]), y, x(v[-1]), y, c, ' stroke-width="1"')]
        out += [f'<circle cx="{x(q):.1f}" cy="{y}" r="3" fill="{c}" opacity="0.25"/>' for q in v]
        out += [line(x(q), y - 6, x(q), y + 6, c, ' stroke-width="1.5"') for q in (v[0], v[-1])]
        out += [f'<rect x="{x(at(v, 0.25)):.1f}" y="{y - 8}" width="{x(at(v, 0.75)) - x(at(v, 0.25)):.1f}" height="16" rx="3" fill="{c}" opacity="0.35"/>', line(x(middle), y - 10, x(middle), y + 10, t['ink'], ' stroke-width="2.5"')]
        out.append(f'<path d="M{x(mean):.1f} {y - 6}l6 6l-6 6l-6 -6z" fill="{t["back"]}" stroke="{t["ink"]}" stroke-width="1.5"/>')
        out.append(text(x(v[-1]) + 8, y + 4, value(v[-1]), t['soft'], 11))
    y, a = end + 30, left
    return out + [line(a, y - 4, a + 24, y - 4, t['soft']), line(a, y - 9, a, y + 1, t['soft']), line(a + 24, y - 9, a + 24, y + 1, t['soft']), text(a + 32, y, 'lowest to highest', t['soft'], 11), f'<rect x="{a + 160}" y="{y - 11}" width="22" height="14" rx="3" fill="{t["soft"]}" opacity="0.35"/>', text(a + 190, y, 'middle half', t['soft'], 11),
                  line(a + 280, y - 12, a + 280, y + 4, t['ink'], ' stroke-width="2.5"'), text(a + 290, y, 'median', t['soft'], 11), f'<path d="M{a + 360} {y - 10}l6 6l-6 6l-6 -6z" fill="{t["back"]}" stroke="{t["ink"]}" stroke-width="1.5"/>', text(a + 372, y, 'average', t['soft'], 11)]


def sizes(t): return spread(t, 'Lossless encoding: distribution of file size', 'each against libwebp’s default for the same image, further left is smaller', ratios,
                            ((50, '50%'), (75, '75%'), (100, '100%'), (150, '150%'), (200, '2×'), (300, '3×'), (500, '5×'), (1000, '10×'), (3000, '30×')), 40, 4000, lambda v: f'{v / 100:.1f}×' if v < 1000 else f'{v / 100:.0f}×')


def times(t): return spread(t, 'Lossless encoding: distribution of speed', 'megapixels a second, further right is quicker', speeds,
                            tuple((v, f'{v:g}') for v in (0.01, 0.1, 1, 10, 100, 1000)), 0.005, 4000, lambda v: f'{v:.0f}' if v >= 10 else f'{v:.1f}')


def by_kind(t):
    out = [text(16, 26, 'Lossless encoding: speed and file size by image type', t['ink'], 14, weight=600), *legend(t, W - 305, 26)]
    for i, (name, starts) in enumerate(KINDS.items()):
        these = [r for r in rows if r[0].startswith(starts)]
        left, top = 64 + (i % 2) * 410, 74 + (i // 2) * 236
        out += [text(left, top - 12, f'{name} <tspan fill="{t["soft"]}" font-weight="400">({len(these):,})</tspan>', t['ink'], 12, weight=600), *chart(t, these, (left, top, 370, 170), MAIN, small=True, most=200)[0]]
    return out + [text(W / 2, 74 + 236 * 2 - 22, NAMED, t['soft'], 11, 'middle')]


if __name__ == '__main__':
    for k, s in enumerate(SETTINGS):
        a, b = speeds(rows, k), ratios(rows, k)
        together = sum(float(r[2]) for r in rows) / sum(float(r[3 + 2 * k]) for r in rows), 100 * sum(float(r[4 + 2 * k]) for r in rows) / sum(float(r[4 + 2 * BASE]) for r in rows)
        print(f'{s[0]:13}{s[1]:12} average {typical(a)[1]:7.2f} MP/s {typical(b)[1]:6.1f}% | together {together[0]:7.2f} MP/s {together[1]:6.1f}% | speed {a[0]:.2f} to {a[-1]:.0f}, size {b[0]:.0f} to {b[-1]:.0f}% | hidden colours lost {lost[k]}, wrong {broken[k]}')
    count = sum(s[0] in MAIN for s in SETTINGS)
    save('spread-speed', 84 + 36 * count + 46, 'How much the speed of lossless encoding varies from image to image, for every setting', times)
    save('spread-size', 84 + 36 * (count - 1) + 46, 'How much the size of lossless files varies from image to image, for every setting', sizes)
    save('frontier', 460, 'Speed and file size of every lossless setting of bwebp, the image package and libwebp', whole(False))
    save('frontier-ranges', 460, 'Speed and file size of every lossless setting, with one standard deviation', whole(True))
    save('everyone', 526, 'Speed and file size of lossless WebP encoders in Blood, C, Rust, Go and C#', everyone)
    save('frontier-kinds', 530, 'Speed and file size of every lossless setting, by image type', by_kind)
