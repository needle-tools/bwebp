#!/usr/bin/env python3
"""Draw how bwebp's lossless files compare with those of Blood's own `image` package. usage: docs/versus.py

docs/versus.tsv  bytes per picture at each encoder's default, for the public suite and the pictures from elsewhere
docs/tiles.tsv   bytes for a crop of kodim03 at (200, 100), 64 to 200 pixels wide and high, repeated 3 x 3 times
"""
import collections, csv, os

here = os.path.dirname(os.path.abspath(__file__))
THEMES = {
    'light': dict(back='#ffffff', ink='#191919', soft='#666666', grid='#e6e6e6', ours='#257de0', theirs='#f47230'),
    'dark': dict(back='#0d1117', ink='#efefef', soft='#9c9c9c', grid='#2a2f37', ours='#338ced', theirs='#e76624'),
}
W = 860
KINDS = {
    'Icons': ('icon_512', 'icon_64'), 'Charts': ('charts',), 'Small PNG test files': ('png_suite',), 'Scanned pages': ('scans',), 'Web pages': ('screenshot_web',),
    'Games': ('screenshot_game',), 'Emoji': ('emoji_72', 'emoji_618'), 'App screenshots': ('app_screens',), 'Cut-outs': ('pngimg',),
    'Pixel art': ('pixel_art',), 'Science': ('science',), 'Grey photos and relief': ('greys_large', 'relief_grey'), 'Maps and comics': ('maps', 'comic'),
    'Textures': ('textures_pk', 'textures_pk01', 'textures_pk02', 'textures_photo', 'textures_plants'),
    'Color photos': ('photo_kodak', 'photo_tecnick', 'photo_wikipedia', 'photos_clic', 'photos_large'),
}


def read(name): return list(csv.DictReader(open(f'{here}/{name}.tsv'), delimiter='\t'))


def text(x, y, s, fill, size=12, anchor='start', weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def line(x1, y1, x2, y2, colour, more=''): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}"{more}/>'


def dot(x, y, colour, t, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{colour}" stroke="{t["back"]}" stroke-width="2"/>'


def legend(t, x, y): return [dot(x, y - 4, t['ours'], t), text(x + 10, y, 'bwebp', t['soft']), dot(x + 72, y - 4, t['theirs'], t), text(x + 82, y, 'Blood’s image package', t['soft'])]


def save(name, height, title, make):
    for theme, t in THEMES.items():
        open(f'{here}/{name}-{theme}.svg', 'w').write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" font-family="system-ui, -apple-system, Segoe UI, sans-serif">\n<title>{title}</title>\n<rect width="{W}" height="{height}" fill="{t["back"]}"/>\n' + '\n'.join(make(t)) + '\n</svg>\n')


rows = [(r['kind'], int(r['bwebp']), int(r['libwebp']), int(r['image'])) for r in read('versus')]


def kinds(t):
    left, right, top, step = 210, 40, 74, 25
    x = lambda v: left + (W - left - right) * (v - 90) / (190 - 90)
    found = []
    for name, folders in KINDS.items():
        these = [r for r in rows if r[0] in folders]
        whole = sum(r[2] for r in these)
        found.append((100 * sum(r[3] for r in these) / whole, 100 * sum(r[1] for r in these) / whole, name, len(these)))
    assert sum(f[3] for f in found) == len(rows)
    found.sort(reverse=True)
    end = top + step * len(found)
    out = [text(16, 26, 'Lossless file size by kind of picture', t['ink'], 14, weight=600), text(16, 46, 'libwebp’s default = 100%, further left is smaller', t['soft']), *legend(t, W - right - 215, 26)]
    for v in range(100, 191, 20): out += [line(x(v), top - 8, x(v), end - 8, t['grid']), text(x(v), end + 10, f'{v}%', t['soft'], 11, 'middle')]
    out.append(line(x(100), top - 8, x(100), end - 8, t['soft'], ' stroke-width="1.5" stroke-dasharray="5 4"'))
    for i, (theirs, ours, name, count) in enumerate(found):
        y = top + step * i + 4
        out += [text(left - 34, y + 4, f'{name} <tspan fill="{t["soft"]}" font-size="11">({count:,})</tspan>', t['ink'], 12, 'end'), line(x(ours), y, x(theirs), y, t['grid'], ' stroke-width="3"'),
                dot(x(ours), y, t['ours'], t), dot(x(theirs), y, t['theirs'], t), text(x(theirs) + 10, y + 4, f'{theirs:.0f}%', t['soft'], 11)]
    return out


def misses(t):
    left, right, top = 210, 90, 70
    limits = [(1.1, 'more than 10% larger'), (1.5, 'more than 50% larger'), (2, 'more than twice as large'), (3, 'more than 3× as large')]
    most = sum(r[3] > 1.1 * r[2] for r in rows)
    x = lambda v: left + (W - left - right) * v / most
    out = [text(16, 26, f'How many of {len(rows):,} pictures come out much larger than libwebp’s', t['ink'], 14, weight=600), text(16, 46, 'lossless, everyone at their default', t['soft']), *legend(t, W - 255, 46)]
    for i, (limit, name) in enumerate(limits):
        y = top + 46 * i
        out.append(text(left - 12, y + 21, name, t['ink'], 12, 'end'))
        for k, (at, colour) in enumerate(((1, t['ours']), (3, t['theirs']))):
            n = sum(r[at] > limit * r[2] for r in rows)
            if n: out.append(f'<rect x="{left}" y="{y + 17 * k}" width="{max(x(n) - left, 2):.1f}" height="15" rx="{min(4, (x(n) - left) / 2):.1f}" fill="{colour}"/>')
            out.append(text(max(x(n), left + 2) + 6 if n else left + 2, y + 17 * k + 12, f'{n:,}', t['ink'], 12))
    return out + [line(left, top - 6, left, top + 46 * len(limits) - 8, t['soft'])]


def tiles(t):
    left, right, top, height = 60, 150, 74, 240
    made = [(int(r['side']), int(r['image']) / 1000, int(r['bwebp']) / 1000) for r in read('tiles')]
    x = lambda v: left + (W - left - right) * (v - made[0][0]) / (made[-1][0] - made[0][0])
    y = lambda v: top + height * (1 - v / 600)
    out = [text(16, 26, 'The same photo, tiled 3 × 3, at 137 slightly different sizes', t['ink'], 14, weight=600), text(16, 46, 'lossless file size in KB, one dot per size', t['soft'])]
    for v in (0, 200, 400, 600): out += [line(left, y(v), W - right, y(v), t['grid']), text(left - 8, y(v) + 4, f'{v}', t['soft'], 11, 'end')]
    for v in (200, 300, 400, 500, 600): out.append(text(x(v), top + height + 18, f'{v} px', t['soft'], 11, 'middle'))
    out.append(text((left + W - right) / 2, top + height + 38, 'width and height of the whole picture', t['soft'], 11, 'middle'))
    out.append('<polyline points="' + ' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b, _ in made) + f'" fill="none" stroke="{t["theirs"]}" stroke-width="1" opacity="0.45"/>')
    out += [dot(x(a), y(b), t['theirs'], t, 4) for a, b, _ in made] + [dot(x(a), y(c), t['ours'], t, 4) for a, _, c in made]
    worst = max(made, key=lambda r: r[1])
    out += [text(W - right + 10, y(made[-1][2]) + 4, 'bwebp', t['ink'], 12, weight=600), text(W - right + 10, y(worst[1]) + 4, 'Blood’s package', t['ink'], 12, weight=600), text(W - right + 10, y(worst[1]) + 20, 'up to 8.6× larger', t['soft'], 11)]
    return out


if __name__ == '__main__':
    save('kinds', 74 + 25 * len(KINDS) + 24, 'Lossless file size by kind of picture, bwebp and the image package against libwebp', kinds)
    save('misses', 262, 'Pictures that come out much larger than libwebp makes them', misses)
    save('tiles', 366, 'File size of the same tiled photo at 137 sizes', tiles)
