#!/usr/bin/env python3
"""Encode the adversarial cases shown in the README and save a small picture of each to docs/hard/.

usage: docs/hard.py BWEBP_LIBRARY BLOOD_IMAGE_LIBRARY KODIM03.png > docs/hard.tsv
The second library comes from bench/others/build.sh. Sizes are bytes of lossless files.
"""
import ctypes, os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here + '/../test')
import adversarial, codecs_shim

codecs_shim.open_library(sys.argv[1])
ours, image = (ctypes.CDLL(os.path.abspath(p)) for p in sys.argv[1:3])
photo = np.asarray(Image.open(sys.argv[3]).convert('RGBA'))


def size(library, effort, a):
    room = ctypes.create_string_buffer(a.tobytes(), a.nbytes * 2 + 65536)
    return library.bwebp_file(room, ctypes.c_uint64(len(room)), a.shape[1], a.shape[0], 101, effort, 1)


def tiled(side): return np.tile(photo[100:100 + side, 200:200 + side], (3, 3, 1))


# name: the picture, and how many of its pixels to show from the top left
CASES = {
    'tiled-288': (tiled(96), 288),
    'tiled-291': (tiled(97), 291),
    'noise-tile': (adversarial.LOSSLESS['tiles_16'][0](), 64),
    'xor': (adversarial.LOSSLESS['xor'][0](), 256),
    'dither': (adversarial.LOSSLESS['ordered_dither'][0](), 96),
    'shuffled': (adversarial.LOSSLESS['shades_256'][0](), 192),
    'grey-ramp': (adversarial.LOSSLESS['grey_ramp'][0](), 1000),
    'stripes': (adversarial.searched(adversarial.SEARCHED['searched_e0_1']), 96),
    'weave': (adversarial.searched(adversarial.SEARCHED['searched_e0_4']), 96),
}
os.makedirs(here + '/hard', exist_ok=True)
print('case', 'width', 'height', 'libwebp', 'bwebp', 'bwebp_fastest', 'image', sep='\t')
for name, (a, show) in CASES.items():
    a = np.ascontiguousarray(a.astype(np.uint8))
    print(name, a.shape[1], a.shape[0], len(codecs_shim.theirs(a, 75, True, 4)[0]), size(ours, 1, a), size(ours, 0, a), size(image, 0, a), sep='\t')
    shown = Image.fromarray(a[:show, :show]).convert('RGB')
    shown.resize((192, 192), Image.LANCZOS if show > 192 else Image.NEAREST).save(f'{here}/hard/{name}.png', optimize=True)
