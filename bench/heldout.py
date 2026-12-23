#!/usr/bin/env python3
"""Race bwebp and libwebp on pictures that bwebp was never tuned on.

`fetch` downloads them from where they were published, about 800 MB, and turns a fixed choice of them
into PNGs in DIR/png/SET. `race` encodes those with both, checks the lossless files with libwebp's decoder
and prints a table by set. Run it as `python3 -I`, since DIR holds other people's files.

usage: python3 -I bench/heldout.py fetch DIR
       python3 -I bench/heldout.py race DIR LIBRARY [EFFORT] [WORKERS] [SET ...]

LIBRARY is what `blood build bwebp.main --release --opt 3 --emit cdylib -o bwebp.dylib` makes.
"""
import io, json, os, sys, tarfile, time, urllib.parse, urllib.request, zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'test'))
import codecs_shim as codecs

AGENT = {'User-Agent': 'Mozilla/5.0 (compatible; image-benchmark/1.0)'}
RAW = 'https://raw.githubusercontent.com/'
# Name: where from, what the authors allow, how to get it, and which of the files to take.
SETS = {
    'png_suite': ('http://www.schaik.com/pngsuite/', 'free to use, copy, modify and distribute', 'tar', 'http://www.schaik.com/pngsuite/PngSuite-2017jul19.tgz', lambda n: n.endswith('.png') and not n.startswith('x'), 1),
    'photos_large': ('http://imagecompression.info/test_images/', 'free to use, with a notice about each picture', 'zip', 'http://imagecompression.info/test_images/rgb8bit.zip', lambda n: n.endswith(('.ppm', '.pnm')), 1),
    'greys_large': ('http://imagecompression.info/test_images/', 'free to use, with a notice about each picture', 'zip', 'http://imagecompression.info/test_images/gray8bit.zip', lambda n: n.endswith(('.pgm', '.pnm')), 1),
    'photos_clic': ('https://clic.compression.cc/', 'Unsplash license', 'zip', 'https://data.vision.ee.ethz.ch/cvl/clic/professional_valid_2020.zip', lambda n: n.endswith('.png'), 1),
    'emoji_618': ('https://openmoji.org/', 'CC BY-SA 4.0', 'zip', 'https://github.com/hfg-gmuend/openmoji/releases/download/15.1.0/openmoji-618x618-color.zip', lambda n: n.endswith('.png'), 45),
    'emoji_72': ('https://openmoji.org/', 'CC BY-SA 4.0', 'zip', 'https://github.com/hfg-gmuend/openmoji/releases/download/15.1.0/openmoji-72x72-color.zip', lambda n: n.endswith('.png'), 45),
    'pixel_art': ('https://opengameart.org/content/dungeon-crawl-32x32-tiles-supplemental', 'CC0', 'zip', 'https://opengameart.org/sites/default/files/Dungeon%20Crawl%20Stone%20Soup%20Full_0.zip', lambda n: n.endswith('.png'), 30),
    'relief_grey': ('https://www.naturalearthdata.com/downloads/50m-gray-earth/', 'public domain', 'map', 'https://naciscdn.org/naturalearth/50m/raster/GRAY_50M_SR.zip', lambda n: n.endswith('.tif'), 1),
    'maps': ('https://www.naturalearthdata.com/downloads/50m-raster-data/', 'public domain', 'map', 'https://naciscdn.org/naturalearth/50m/raster/HYP_50M_SR.zip', lambda n: n.endswith('.tif'), 1),
    'scans': ('https://github.com/tesseract-ocr/test', 'Apache 2.0', 'git', 'tesseract-ocr/test@232ff181c66516116ec0e84c4963f70de15050fd', lambda n: n.endswith(('.tif', '.png', '.jpg')), 1),
    'science': ('https://github.com/scikit-image/scikit-image', 'BSD and as listed with each picture', 'git', 'scikit-image/scikit-image@8adf72f541863d93cdadb8b3d07e30edaa67bbb5', lambda n: '/data/' in n and n.endswith(('.png', '.tif', '.jpg')), 1),
    'charts': ('https://github.com/matplotlib/matplotlib', 'Matplotlib license, BSD compatible', 'git', 'matplotlib/matplotlib@f0f561f78a85c3cf04c7560b9891dca1a4573e0a', lambda n: 'baseline_images' in n and n.endswith('.png'), 18),
    'app_screens': ('https://github.com/godotengine/godot-docs', 'CC BY 3.0', 'git', 'godotengine/godot-docs@a272665d44635ec24da0d73835198b3273c58053', lambda n: n.endswith(('.png', '.webp')), 20),
    'comic': ('https://www.peppercarrot.com/', 'CC BY 4.0', 'list', ['https://www.peppercarrot.com/0_sources/ep01_Potion-of-Flight/low-res/en_Pepper-and-Carrot_by-David-Revoy_E01P0%d.jpg' % i for i in (1, 2, 3)], None, 1),
    'film_emoji': ('https://googlefonts.github.io/noto-emoji-animation/', 'CC BY 4.0', 'film', ['https://fonts.gstatic.com/s/e/notoemoji/latest/%s/512.webp' % c for c in '1f600 1f602 1f60d 1f621 1f62d 1f631 1f389 1f525 2764_fe0f 1f680 1f984 1f40d 1f98b 1f327_fe0f 1f44d 1f440 1f916 1f4a9 1f338 1f3b6'.split()], None, 1),
}


def get(url):
    for wait in (2, 10, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
                return r.read()
        except Exception as e:
            if not wait or getattr(e, 'code', 0) in (403, 429): raise
            time.sleep(wait)


def pictures(kind, link, wanted, every):
    """Name and bytes of the chosen files."""
    if kind == 'list':
        for u in link:
            yield u.split('/')[-1], get(u)
            time.sleep(1)
        return
    if kind == 'film':
        for u in link: yield u.split('/')[-2] + '.webp', get(u)
        return
    if kind == 'git':
        repo, at = link.split('@')
        names = sorted(t['path'] for t in json.loads(get(f'https://api.github.com/repos/{repo}/git/trees/{at}?recursive=1'))['tree'] if wanted(t['path'].lower()))
        for n in names[::every]: yield n, get(RAW + f'{repo}/{at}/' + urllib.parse.quote(n))
        return
    data = io.BytesIO(get(link))
    if kind == 'tar':
        with tarfile.open(fileobj=data) as t:
            for n in sorted(n for n in t.getnames() if wanted(n.lower().split('/')[-1]))[::every]: yield n, t.extractfile(n).read()
        return
    with zipfile.ZipFile(data) as z:
        for n in sorted(n for n in z.namelist() if wanted(n.lower()) and '__MACOSX' not in n)[::every]: yield n, z.read(n)


def fetch(folder):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 200_000_000
    for name, (_, _, kind, link, wanted, every) in SETS.items():
        to = os.path.join(folder, 'png', name)
        if os.path.exists(to + '/done'): continue
        os.makedirs(to, exist_ok=True)
        count = 0
        for path, data in pictures(kind, link, wanted, every):
            base = f'{count:03}_' + ''.join(c if c.isalnum() or c in '-_' else '_' for c in os.path.splitext(path.split('/')[-1])[0])[:40]
            try:
                im = Image.open(io.BytesIO(data))
                if kind == 'film':
                    with open(f'{to}/{base}.webp', 'wb') as f: f.write(data)
                elif kind == 'map':
                    im.load()
                    # Parts of the world, as nobody wants all of it in one picture.
                    for k, (x, y) in enumerate(((5200, 700), (2000, 1200), (8000, 900), (5600, 2300), (0, 4400))):
                        im.crop((x, y, x + 1600, y + 1000)).convert('RGBA').save(f'{to}/{count:03}_{k}.png')
                else:
                    if im.mode.startswith(('I', 'F')): raise ValueError('more than 8 bits')
                    im.convert('RGBA').save(f'{to}/{base}.png', compress_level=3)
                count += 1
            except Exception as e:
                print(f'{name}: {path} left out, {str(e)[:80]}')
        print(f'{name}: {count} files', flush=True)
        open(to + '/done', 'w').close()


def one(job):
    """One picture at one effort: both times and sizes, and whether libwebp reads our file as the picture."""
    import numpy as np
    from PIL import Image
    path, library, effort, lossless = job
    Image.MAX_IMAGE_PIXELS = None
    codecs.open_library(library)
    a = np.asarray(Image.open(path).convert('RGBA'))
    if max(a.shape) > 16383: return None
    method, quality = ((0, 0), (4, 75), (6, 100))[effort] if lossless else ((0, 75), (4, 75), (6, 75))[effort]
    best = [1 << 62, 1 << 62]
    for _ in range(3 if a.size < 4_000_000 else 1):
        d, t = codecs.ours(a, 101 if lossless else 75, effort)
        other, u = codecs.theirs(a, quality, lossless, method)
        best = [min(best[0], t), min(best[1], u)]
    got = codecs.read(d)[0]
    right = got == a.tobytes() if lossless else len(got) == a.nbytes
    return path, a.shape[1], a.shape[0], best[0], best[1], len(d), len(other), right


def race(folder, library, effort, workers, sets, lossless=True):
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(os.path.join(folder, 'png', s, f), library, effort, lossless) for s in sets for f in sorted(os.listdir(os.path.join(folder, 'png', s))) if f.endswith('.png')]
    with ProcessPoolExecutor(workers) as pool: rows = [r for r in pool.map(one, jobs) if r]
    print(f'{"set":14} {"count":>5} {"time":>7} {"quicker":>7} {"size":>7} {"median":>7} {"smaller":>7} {"10% larger":>10} {"wrong":>5}')
    for s in [*sets, 'all']:
        part = [r for r in rows if s == 'all' or r[0].split('/')[-2] == s]
        if not part: continue
        ratio = sorted(r[5] / r[6] for r in part)
        total = lambda k: sum(r[k] for r in part)
        print(f'{s:14} {len(part):5} {total(3) / total(4):6.2f}x {sum(r[3] < r[4] for r in part):7} {100 * total(5) / total(6) - 100:+6.1f}% {100 * ratio[len(ratio) // 2] - 100:+6.1f}% '
              f'{sum(r < 1 for r in ratio):7} {sum(r > 1.1 for r in ratio):10} {sum(not r[7] for r in part):5}')
    return rows


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('fetch', 'race'): sys.exit(__doc__)
    if sys.argv[1] == 'fetch': sys.exit(fetch(sys.argv[2]))
    folder, library, *rest = sys.argv[2:]
    effort, workers = int(rest[0]) if rest else 1, int(rest[1]) if len(rest) > 1 else 3
    rows = race(folder, library, effort, workers, rest[2:] or [s for s in SETS if s != 'film_emoji'], os.environ.get('LOSSY') is None)
    if os.environ.get('ROWS'): json.dump(rows, open(os.environ['ROWS'], 'w'))
