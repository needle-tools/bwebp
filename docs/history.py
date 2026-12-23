#!/usr/bin/env python3
"""Draw docs/history.tsv as SVG, for light and dark pages. usage: docs/history.py"""
import csv, os

here = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(here + '/history.tsv'), delimiter='\t'))
THEMES = {
    'light': dict(back='#ffffff', ink='#191919', soft='#666666', grid='#e6e6e6', band='#f6f6f6', lines=['#257de0', '#f47230', '#00b894']),
    'dark': dict(back='#0d1117', ink='#efefef', soft='#9c9c9c', grid='#2a2f37', band='#151b23', lines=['#338ced', '#e76624', '#00a888']),
}
W, LEFT, RIGHT, MOST = 860, 56, 150, 2000
PHASES = [(0, 245, '14 images'), (245, 457, 'public suite'), (457, 640, 'tuning'), (640, 1540, 'four subagents, “make it 5× faster”'), (1540, MOST, 'adversarial agent')]


def x(tokens): return LEFT + (W - LEFT - RIGHT) * tokens / MOST


def series(name): return [(int(r['tokens']), float(r[name])) for r in rows if r[name]]


def text(px, py, s, fill, size=12, anchor='start', weight=400):
    return f'<text x="{px:.1f}" y="{py:.1f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def panel(t, top, height, low, high, ticks, unit, title, lines, base, phases):
    """One chart: `lines` holds a name, its points and its colour each, `base` is where libwebp is."""
    y = lambda v: top + height * (high - v) / (high - low)
    out = [text(LEFT, top - (34 if phases else 14), title, t['ink'], 14, weight=600)]
    for i, (a, b, name) in enumerate(PHASES):
        if i % 2 == 0: out.append(f'<rect x="{x(a):.1f}" y="{top}" width="{x(b) - x(a):.1f}" height="{height}" fill="{t["band"]}"/>')
        if phases: out.append(text((x(a) + x(b)) / 2, top - 8, name, t['soft'], 11, 'middle'))
    for v in ticks:
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{t["grid"]}"/>')
        out.append(text(LEFT - 8, y(v) + 4, f'{v}{unit}', t['soft'], 11, 'end'))
    out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(base):.1f}" y2="{y(base):.1f}" stroke="{t["soft"]}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    ends = []
    for name, points, colour in lines:
        out.append('<polyline points="' + ' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b in points) + f'" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round"/>')
        for a, b in points: out.append(f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="4" fill="{colour}" stroke="{t["back"]}" stroke-width="2"/>')
        a, b = points[-1]
        ends.append([y(b) + 4, f'{b:g}{unit}', name])
    # The dashed line's own label gives way to those of the lines that end near it.
    ends.append([y(base) + 4, '', 'libwebp'])
    ends.sort()
    for i in range(1, len(ends)): ends[i][0] = max(ends[i][0], ends[i - 1][0] + 16)
    for py, value, name in ends:
        out.append(f'<text x="{W - RIGHT + 8}" y="{py:.1f}" font-size="12" fill="{t["soft"]}">' + (f'<tspan fill="{t["ink"]}" font-weight="600">{value}</tspan> ' if value else '') + f'{name}</text>')
    return out


def axis(t, y):
    out = [text(x(v), y, f'{v / 1000:g}M' if v else '0', t['soft'], 11, 'middle') for v in (0, 250, 500, 750, 1000, 1250, 1500, 1750)]
    return out + [text((LEFT + W - RIGHT) / 2, y + 18, 'tokens written so far', t['soft'], 11, 'middle')]


def save(name, height, title, make):
    for theme, t in THEMES.items():
        body = '\n'.join(make(t))
        open(f'{here}/{name}-{theme}.svg', 'w').write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" font-family="system-ui, -apple-system, Segoe UI, sans-serif">\n<title>{title}</title>\n<rect width="{W}" height="{height}" fill="{t["back"]}"/>\n{body}\n</svg>\n')


save('lossless', 500, 'Lossless encoder: speed and file size of every version', lambda t:
     panel(t, 50, 210, 0, 13, (0, 4, 8, 12), '×', 'Lossless encoder: times as fast as libwebp', [('bwebp', series('encode_lossless'), t['lines'][0])], 1, True)
     + panel(t, 304, 140, 98, 112, (100, 104, 108, 112), '%', 'File size, libwebp = 100%', [('bwebp', series('size_lossless'), t['lines'][0])], 100, False)
     + axis(t, 462))
save('others', 330, 'Lossy encoder and both decoders: speed of every version', lambda t:
     panel(t, 50, 224, 0, 6, (0, 2, 4, 6), '×', 'Everything else: times as fast as libwebp', [
         ('lossy encoder', series('encode_lossy'), t['lines'][0]), ('lossless decoder', series('decode_lossless'), t['lines'][1]), ('lossy decoder', series('decode_lossy'), t['lines'][2])], 1, True)
     + axis(t, 292))
