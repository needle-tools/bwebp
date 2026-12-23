#!/usr/bin/env python3
"""Pictures made to be hard for bwebp, against libwebp in the same process.

Every file must decode to the right pixels. It may be 10% larger than libwebp's and take 10% longer; what
goes beyond that is listed as FAIL, also when it has been known for long. Lossless files are compared with
-m 0 -q 0, -m 4 -q 75 and -m 6 -q 100 for efforts 0 to 2, lossy ones with the smallest libwebp file of
at least the same PSNR, tried at every tenth quality; "none" means that no libwebp file is as good. libwebp's own
lossy films get half transparent pixels wrong too.

usage: test/adversarial.py LIBRARY [CASE ...]

LIBRARY is what `blood build bwebp.main --release --opt 3 --emit cdylib -o bwebp.dylib` makes; files are
only decoded with bwebp too if it exports bwebp_decode.
"""
import multiprocessing, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codecs_shim as codecs

LIMIT = 1.1


def smooth(h, w, s, seed=0, amp=60):
    """Random hills about `s` pixels wide."""
    g = np.random.default_rng(seed).normal(size=(h // s + 3, w // s + 3))
    y, x = np.arange(h) / s, np.arange(w) / s
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = (y - yi)[:, None], (x - xi)[None]
    return 128 + amp * ((g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx) * (1 - fy) + (g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx) * fy)


def opaque(a):
    a = np.clip(a, 0, 255)
    out = np.full(a.shape[:2] + (4,), 255, np.uint8)
    out[..., :3] = a if a.ndim == 3 else a[..., None]
    return out


def grey(h, w, noise): return opaque(smooth(h, w, 40, 1) + np.random.default_rng(1).normal(size=(h, w)) * noise)


def photo(h, w, noise=3): return opaque(np.stack([smooth(h, w, 40, i) for i in range(3)], -1) + np.random.default_rng(1).normal(size=(h, w, 1)) * noise)


def grid(h, w): return np.mgrid[0:h, 0:w]


def ordered(h, w):
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) * 16
    return opaque((smooth(h, w, 200, 3) > np.tile(b, (h // 4 + 1, w // 4 + 1))[:h, :w]) * 255)


def checker(size, one, other, h=480, w=640):
    y, x = grid(h, w)
    return opaque(np.where(((x // size + y // size) & 1)[..., None], one, other))


def searched(g):
    """A picture from the parameters an automatic search ended with."""
    r = np.random.default_rng(g['seed'])
    w, h, kind, n = int(g['w']), int(g['h']), int(g['kind']), max(1, int(g['colours']))
    if w * h > 700000:
        s = (700000 / (w * h)) ** .5
        w, h = max(1, int(w * s)), max(1, int(h * s))
    y, x = grid(h, w)
    shades = r.integers(0, 256, (n, 3), np.uint8)
    if g['grey'] > .6: shades = np.repeat(shades[:, :1], 3, 1)
    hill = max(3, int(g['scale']))
    if kind == 0: a = shades[np.clip(smooth(h, w, hill, g['seed'] % 1000, g['amp']), 0, 255).astype(int) * n // 256]
    elif kind == 3: a = shades[r.integers(0, n, int(g['period']))][(x + y * int(g['shift'])) % int(g['period'])]
    elif kind == 4:
        c, m = int(g['cell']), max(1, int(g['lines']))
        tiles, which = shades[r.integers(0, n, (m, c, c))], r.integers(0, m, (h // c + 1, w // c + 1))
        a = tiles[which[y // c, x // c], y % c, x % c]
    elif kind == 6: a = shades[((x // int(g['cell'])) * int(g['lines']) + (y // int(g['cell'])) * int(g['shift'] + 1)) % n]
    elif kind == 7:
        line, start = r.integers(0, n, int(g['period']) * 7 + 1), r.integers(0, int(g['period']) * 7 + 1, h)
        a = shades[line[(start[:, None] + x) % len(line)]]
    a = a.copy()
    if g['noise'] > .6: a = (a + r.integers(0, 2 + int((g['noise'] - .6) * 20), (h, w, 1 if g['grey'] > .5 else 3))).astype(np.uint8)
    if g['dup'] > .5:
        d = max(1, int(g['lines']))
        a = a[y[:, 0] // d * d if g['dup'] > .75 else y[:, 0] % max(d, h // 3 + 1)]
    if g['fresh'] > .5:
        z = r.random((h, w)) < (g['fresh'] - .5) ** 3
        a[z] = r.integers(0, 256, (int(z.sum()), 3))
    out = np.full((h, w, 4), 255, np.uint8)
    out[..., :3] = a
    if g['alpha'] > .75: out[..., 3] = np.clip(smooth(h, w, hill, 7, 100) + 60, 0, 255)
    elif g['alpha'] > .6: out[..., 3] = (out[..., 0] > 127) * 255
    return out


# name: seed and parameters
SEARCHED = {
    'searched_e1_0': {'w': 184.327, 'h': 260.013, 'colours': 320.64, 'period': 1.42, 'lines': 2.559, 'noise': 0.318, 'amp': 63.905, 'scale': 93.15, 'dup': 0.13, 'shift': 18.271, 'alpha': 1.0, 'grey': 0.595, 'fresh': 0.618, 'kind': 7.911, 'cell': 20.816, 'seed': 462541391},
    'searched_e1_1': {'w': 587.098, 'h': 2000.0, 'colours': 395.777, 'period': 3.287, 'lines': 2.477, 'noise': 0.452, 'amp': 114.532, 'scale': 16.689, 'dup': 0.56, 'shift': 0.0, 'alpha': 0.802, 'grey': 0.589, 'fresh': 0.363, 'kind': 4.113, 'cell': 4.388, 'seed': 742714598},
    'searched_e1_2': {'w': 1277.265, 'h': 530.258, 'colours': 38.646, 'period': 4.338, 'lines': 4.536, 'noise': 0.171, 'amp': 41.473, 'scale': 58.013, 'dup': 0.653, 'shift': 40.0, 'alpha': 0.595, 'grey': 0.685, 'fresh': 0.391, 'kind': 0.578, 'cell': 16.887, 'seed': 456264592},
    'searched_e1_3': {'w': 224.808, 'h': 451.535, 'colours': 18.74, 'period': 2.255, 'lines': 1.67, 'noise': 0.27, 'amp': 13.881, 'scale': 22.672, 'dup': 0.993, 'shift': 30.987, 'alpha': 0.791, 'grey': 0.759, 'fresh': 0.488, 'kind': 7.99, 'cell': 5.412, 'seed': 388847792},
    'searched_e1_4': {'w': 2000.0, 'h': 199.942, 'colours': 64.51, 'period': 308.454, 'lines': 54.768, 'noise': 0.022, 'amp': 35.273, 'scale': 69.999, 'dup': 0.236, 'shift': 31.011, 'alpha': 0.353, 'grey': 0.46, 'fresh': 0.057, 'kind': 0.403, 'cell': 31.115, 'seed': 292035009},
    'searched_e0_0': {'w': 141.532, 'h': 2000.0, 'colours': 37.627, 'period': 200.361, 'lines': 45.18, 'noise': 0.486, 'amp': 48.992, 'scale': 276.931, 'dup': 0.226, 'shift': 20.787, 'alpha': 0.554, 'grey': 0.641, 'fresh': 0.055, 'kind': 3.785, 'cell': 10.626, 'seed': 97804000},
    'searched_e0_1': {'w': 1466.676, 'h': 231.284, 'colours': 240.397, 'period': 14.736, 'lines': 43.428, 'noise': 0.334, 'amp': 47.663, 'scale': 234.541, 'dup': 0.366, 'shift': 29.109, 'alpha': 0.968, 'grey': 0.455, 'fresh': 0.552, 'kind': 6.538, 'cell': 1.012, 'seed': 733491566},
    'searched_e0_2': {'w': 647.863, 'h': 1168.855, 'colours': 122.911, 'period': 1.602, 'lines': 2.753, 'noise': 0.286, 'amp': 86.342, 'scale': 101.356, 'dup': 0.965, 'shift': 0.889, 'alpha': 0.407, 'grey': 0.303, 'fresh': 0.661, 'kind': 7.99, 'cell': 1.365, 'seed': 752638329},
    'searched_e0_3': {'w': 234.819, 'h': 1422.402, 'colours': 64.755, 'period': 10.596, 'lines': 1.254, 'noise': 0.096, 'amp': 116.832, 'scale': 300.0, 'dup': 0.157, 'shift': 13.899, 'alpha': 0.913, 'grey': 0.456, 'fresh': 0.333, 'kind': 3.919, 'cell': 11.469, 'seed': 125682340},
    'searched_e0_4': {'w': 243.2, 'h': 133.113, 'colours': 14.268, 'period': 40.449, 'lines': 1.008, 'noise': 0.0, 'amp': 27.663, 'scale': 262.172, 'dup': 0.127, 'shift': 33.737, 'alpha': 0.837, 'grey': 0.115, 'fresh': 0.485, 'kind': 3.493, 'cell': 33.047, 'seed': 784694973},
}


def patches():
    """Two small things move over a half transparent ground."""
    f = np.zeros((4, 32, 32, 4), np.uint8)
    f[...] = (90, 90, 90, 128)
    for i in (1, 2, 3):
        f[i:, 2:6, 2 + i * 4:6 + i * 4] = (255, 0, 0, 255)
        f[i:, 24:28, 20:24] = (0, 40 * i, 0, 255)
    return f


def long_film():
    f = np.tile(photo(40, 40), (600, 1, 1, 1))
    for i in range(600): f[i:, i % 40, i * 7 % 40, 0] ^= 255
    return f


r = np.random.default_rng
LOSSLESS = {
    'grey_large': (lambda: grey(1200, 1000, 2), (0, 1, 2)),
    'grey_small': (lambda: grey(200, 300, 1), (0, 1, 2)),
    'grey_ramp': (lambda: opaque(sum(grid(1200, 1000)) // 9 % 256), (0, 1)),
    'shades_256': (lambda: opaque(r(5).integers(0, 256, (256, 3))[np.clip(smooth(1200, 1000, 30, 5), 0, 255).astype(int)]), (0, 1)),
    'ordered_dither': (lambda: ordered(1200, 1000), (0, 1)),
    'icon_16': (lambda: photo(16, 16, 2), (0, 1, 2)),
    'one_row': (lambda: photo(1, 16383, 2), (0, 1, 2)),
    'one_column': (lambda: photo(16383, 1, 2), (0, 1, 2)),
    'one_pixel': (lambda: opaque(np.zeros((1, 1))), (0, 1, 2)),
    'xor': (lambda: opaque((lambda y, x: (x ^ y) & 255)(*grid(1000, 1000))), (0, 1)),
    'noise': (lambda: r(1).integers(0, 256, (500, 500, 4), np.uint8), (0, 1, 2)),
    'flat': (lambda: opaque(np.full((3000, 3000), 77)), (0, 1)),
    'tiles_16': (lambda: opaque(np.tile(r(1).integers(0, 256, (16, 16, 3)), (64, 64, 1))), (0, 1)),
}
LOSSY = {
    'checker_8': (lambda: checker(8, (255,) * 3, (0,) * 3), (30, 75, 95)),
    'checker_red_cyan': (lambda: checker(4, (255, 0, 0), (0, 255, 255)), (30, 75, 95)),
    'sky': (lambda: opaque((lambda y, x: np.stack([90 + y / 8, 140 + y / 9.6, 220 + y / 24], -1))(*grid(480, 640))), (30, 75, 95)),
    'photo': (lambda: photo(480, 640), (5, 30, 75, 95)),
    'noise_colour': (lambda: opaque(r(1).integers(0, 256, (400, 400, 3))), (5, 75, 100)),
}
FILMS = {'film_half_clear': patches, 'film_long': long_film, 'film_pan': lambda: np.stack([np.roll(photo(120, 200), i * 5, 1) for i in range(8)])}


def psnr(got, a): return 10 * np.log10(65025 / max(1e-9, ((np.frombuffer(got, np.uint8).reshape(a.shape)[..., :3].astype(float) - a[..., :3]) ** 2).mean()))


def fastest(runs, *works):
    best = [1 << 62] * len(works)
    for _ in range(runs):
        for k, work in enumerate(works):
            data, ns = work()
            best[k] = min(best[k], ns)
            works[k].last = data
    return best


def work(f, *args):
    def go(): return f(*args)
    return go


def verdict(wrong, time, size):
    why = [wrong] if wrong else []
    if time > LIMIT: why.append('slow')
    if size > LIMIT: why.append('large')
    return ('FAIL ' + ', '.join(why)) if why else 'ok'


def lossless(name):
    made = LOSSLESS[name] if name in LOSSLESS else (lambda: searched(SEARCHED[name]), (0, 1))
    a = made[0]()
    for effort in made[1]:
        method, quality = ((0, 0), (4, 75), (6, 100))[effort]
        x, y = work(codecs.ours, a, 101, effort), work(codecs.theirs, a, quality, True, method)
        s, t = fastest(9 if a.size < 400000 else 3 if effort < 2 else 1, x, y)
        got, wrong = codecs.read(x.last)[0], ''
        if got != a.tobytes(): wrong = 'wrong pixels'
        elif codecs.lib.adv_can_decode() and codecs.read_ours(x.last, a.nbytes)[0] != got: wrong = 'decoders differ'
        ratio = len(x.last) / len(y.last)
        yield f'{name} effort {effort}', s / t, ratio, verdict(wrong, s / t, ratio)


def lossy(name):
    picture, qualities = LOSSY[name]
    a = picture()
    others = sorted((len(d), psnr(codecs.read(d)[0], a)) for d in (codecs.theirs(a, q, False, 4)[0] for q in range(0, 101, 10)))
    for q in qualities:
        x, y = work(codecs.ours, a, q, 1), work(codecs.theirs, a, q, False, 4)
        s, t = fastest(3, x, y)
        got, wrong = codecs.read(x.last)[0], ''
        if len(got) != a.nbytes: wrong = 'refused'
        elif codecs.lib.adv_can_decode() and codecs.read_ours(x.last, a.nbytes)[0] != got: wrong = 'decoders differ'
        good = [n for n, p in others if got and p >= psnr(got, a)]
        ratio = len(x.last) / good[0] if good else 0
        yield f'{name} quality {q}', s / t, ratio, verdict(wrong, s / t, ratio)


def film(name):
    f = FILMS[name]()
    for q in (101, 75):
        x, y = work(codecs.ours_film, f, 50, q, 1), work(codecs.theirs_film, f, 50, 75, q > 100, 4)
        s, t = fastest(3, x, y)
        got, ends = codecs.read_film(x.last)
        shown, wrong = np.frombuffer(got, np.uint8).reshape((-1,) + f.shape[1:]), '' if got else 'refused'
        at = 0
        for i in range(len(f) if got else 0):
            while at < len(ends) - 1 and ends[at] <= i * 50: at += 1
            seen = f[i][..., 3] > 0
            if (shown[at][..., 3] != f[i][..., 3]).any(): wrong = 'wrong alpha'
            elif q > 100 and (shown[at] != f[i])[seen].any(): wrong = 'wrong pixels'
        ratio = len(x.last) / len(y.last)
        yield f'{name} {"lossless" if q > 100 else "lossy"}', s / t, ratio, verdict(wrong, s / t, ratio)


def case(name, library, out):
    codecs.open_library(library)
    for row in (film if name in FILMS else lossy if name in LOSSY else lossless)(name): out.put((name, row))


def one(job):
    """A case in a process of its own, so that a crash or a hang is a result too."""
    name, library = job
    context = multiprocessing.get_context('spawn')
    out = context.Queue()
    p = context.Process(target=case, args=(name, library, out))
    p.start()
    p.join(240)  # libwebp's slowest effort needs a while for a single row, more so on a busy machine
    hung = p.is_alive()
    if hung: p.kill(); p.join()
    rows = []
    while True:
        try: rows.append(out.get(timeout=.3)[1])
        except Exception: break
    if hung or p.exitcode: rows.append((name, 0, 0, 'FAIL ' + ('hangs' if hung else f'crashes, exit code {p.exitcode}')))
    return rows


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    from concurrent.futures import ThreadPoolExecutor
    codecs.open_library(sys.argv[1])
    names = sys.argv[2:] or [*LOSSLESS, *SEARCHED, *LOSSY, *FILMS]
    failed = total = 0
    with ThreadPoolExecutor(3) as pool:
        for rows in pool.map(one, [(n, sys.argv[1]) for n in names]):
            for name, time, size, what in rows:
                total += 1
                failed += what != 'ok'
                print(f'{name:32} time {time:5.2f}x  size', f'{size:6.2f}x' if size else '   none', f' {what}', flush=True)
    print(f'{total - failed} of {total} pass')
    sys.exit(bool(failed))
