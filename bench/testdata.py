#!/usr/bin/env python3
"""Fetch the pictures the benchmarks and tests use, about 2 GB, from where they were published.

`fetch` skips what is already there, so it can be run again after an interruption:
  DIR/qoi-suite           2,848 PNGs in 13 folders, for bench/lossless.c, bench/lossy.c and bench/wasm.mjs
  DIR/heldout             876 pictures from 14 other places, for bench/heldout.py
  DIR/gifs                the 12 GIFs, for bench/animation.c
  DIR/libwebp-test-data   what libwebp tests its decoder with, for test/conformance.py and test/decode.py

`films` turns the GIFs, and web pages from the suite as if somebody scrolled through them, into raw frames
in DIR/films, about 800 MB, and writes DIR/films/list.txt for bench/animation.c. It needs Pillow.

Run it as `python3 -I`, since DIR holds other people's files.

usage: python3 -I bench/testdata.py fetch DIR
       python3 -I bench/testdata.py films DIR
"""
import glob, hashlib, os, shutil, subprocess, sys, tarfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = {'User-Agent': 'Mozilla/5.0 (compatible; image-benchmark/1.0)'}
SUITE = 'https://qoiformat.org/benchmark/qoi_benchmark_suite.tar'
LIBWEBP = 'https://chromium.googlesource.com/webm/libwebp-test-data'


def opened(url): return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120)


def suite(to):
    """The archive is read as it arrives, so it never needs room of its own."""
    if os.path.exists(to + '/done'): return
    count = 0
    with opened(SUITE) as r, tarfile.open(fileobj=r, mode='r|') as t:
        for m in t:
            parts = m.name.split('/')
            if not m.isfile() or not m.name.lower().endswith(('.png', '.txt')) or len(parts) < 2 or '..' in parts or parts[-1].startswith('.'): continue
            folder = os.path.join(to, parts[-2])
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, parts[-1]), 'wb') as f: shutil.copyfileobj(t.extractfile(m), f)
            count += m.name.endswith('.png')
    open(to + '/done', 'w').close()
    print(f'qoi-suite: {count} pictures')


def gifs(to):
    os.makedirs(to, exist_ok=True)
    for line in open(HERE + '/gifs.tsv').read().splitlines()[1:]:
        name, sha1, url = line.split('\t')[:3]
        path = os.path.join(to, name)
        if os.path.exists(path) and hashlib.sha1(open(path, 'rb').read()).hexdigest() == sha1: continue
        with opened(url) as r: data = r.read()
        if hashlib.sha1(data).hexdigest() != sha1: print(f'{name}: changed since we used it')
        with open(path, 'wb') as f: f.write(data)
        time.sleep(10)  # Wikimedia turns away anyone quicker.


def films(folder):
    from PIL import Image
    to = folder + '/films'
    os.makedirs(to, exist_ok=True)
    lines = []

    def put(name, frames):
        path = f'{to}/{name}.rgba'
        with open(path, 'wb') as f:
            for x in frames: f.write(x.convert('RGBA').tobytes())
        lines.append(f'{name} {frames[0].width} {frames[0].height} {len(frames)} 50 {path}\n')

    for line in open(HERE + '/gifs.tsv').read().splitlines()[1:]:
        name = line.split('\t')[0]
        im = Image.open(f'{folder}/gifs/{name}')
        frames = []
        for i in range(min(im.n_frames, 60)): im.seek(i); frames.append(im.convert('RGBA'))
        put('gif' + name[:2], frames)
    # A few steps down each page, with pauses.
    for k, path in enumerate(sorted(glob.glob(folder + '/qoi-suite/screenshot_web/*.png'))):
        im = Image.open(path).convert('RGBA')
        w, h = min(im.width, 1280), 720
        if im.height < h + 400: continue
        put(f'scroll{k:02}', [im.crop((0, y, w, y + h)) for y in [min(im.height - h, s * 37) for s in (0, 0, 1, 2, 4, 7, 10, 12, 13, 13, 13, 14)]])
    open(to + '/list.txt', 'w').writelines(lines)
    print(f'films: {len(lines)}')


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('fetch', 'films'): sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[2])
    if sys.argv[1] == 'films': sys.exit(films(folder))
    os.makedirs(folder, exist_ok=True)
    suite(folder + '/qoi-suite')
    gifs(folder + '/gifs')
    if not os.path.exists(folder + '/libwebp-test-data'): subprocess.run(['git', 'clone', '-q', '--depth', '1', LIBWEBP, folder + '/libwebp-test-data'], check=True)
    subprocess.run([sys.executable, '-I', HERE + '/heldout.py', 'fetch', folder + '/heldout'], check=True)
