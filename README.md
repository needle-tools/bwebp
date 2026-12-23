# bwebp

A fast lossless WebP encoder for screenshots, written in [Blood](https://github.com/anomalyco/blood). It runs natively and as a 120 KB WebAssembly module with no imports.

## Build

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh                                  # dist/bwebp and dist/bwebp.wasm
blood test                                  # unit tests
python3 test/roundtrip.py dist/bwebp        # 2,412 encodings, decoded with libwebp's dwebp
python3 test/conformance.py dist/bwebp DIR   # libwebp's test files, see below
```

## Use

```sh
dist/bwebp [--blend] [--effort=0|1|2] WIDTH HEIGHT IN.rgba OUT.webp
```

`IN.rgba` holds plain RGBA bytes. `--effort` goes from 0, the quickest, over 1, the default, to 2, the smallest files. `--blend` lets fully transparent pixels lose their hidden colour, which makes animation frames smaller.

From JavaScript:

```js
const { instance } = await WebAssembly.instantiate(bytes, {});
const e = instance.exports;
e.__wasm_call_ctors();

function encode(rgba, width, height, exact = true, effort = 1) {
  const room = width * height * 5 + 65536;
  const from = e.blood_alloc(rgba.length, 16) >>> 0;
  const to = e.blood_alloc(room, 16) >>> 0;
  if (!from || !to) throw new Error('Out of memory');
  new Uint8Array(e.memory.buffer).set(rgba, from);
  const size = e.bwebp_encode(from, rgba.length, width, height, exact ? 1 : 0, effort, to, room) >>> 0;
  const stream = new Uint8Array(e.memory.buffer).slice(to, to + size);
  e.blood_free(from, rgba.length);
  e.blood_free(to, room);
  return stream; // the payload of a VP8L chunk
}
```

The result is a bare VP8L bitstream. It still needs its `VP8L` chunk header and a RIFF header to be a file.

## Speed

3024 × 1964 pixels in WebKit on an M2 Max, against libwebp's WebAssembly build without SIMD.

Effort 1 and 2 against method 2, quality 55:

| Picture | Effort 1 | Effort 2 | libwebp |
| --- | --- | --- | --- |
| Code page | 60 ms, 109 KB | 138 ms, 105 KB | 229 ms, 106 KB |
| Encyclopedia article | 119 ms, 290 KB | 194 ms, 277 KB | 285 ms, 298 KB |
| Documentation page | 70 ms, 154 KB | 148 ms, 148 KB | 1,366 ms, 186 KB |
| Book page, dense text | 96 ms, 180 KB | 157 ms, 173 KB | 200 ms, 181 KB |
| Photo gallery | 228 ms, 2,584 KB | 622 ms, 2,472 KB | 2,419 ms, 2,530 KB |
| Map | 257 ms, 5,730 KB | 570 ms, 5,545 KB | 2,754 ms, 5,584 KB |

Effort 0 against libwebp's quickest setting, method 0 at quality 0:

| Picture | Effort 0 | libwebp |
| --- | --- | --- |
| Code page | 51 ms, 114 KB | 122 ms, 873 KB |
| Photo gallery | 151 ms, 2,645 KB | 202 ms, 3,033 KB |
| Map | 171 ms, 5,785 KB | 222 ms, 6,260 KB |

libwebp still does better on some small pictures. In its own test files, most of them under 400 pixels wide, it is quicker on about half at effort 2, usually by a few milliseconds, and its files are smaller on about a third, mostly by less than 2%.

The WebAssembly module's memory grows to about 380 MB for pictures of this size at effort 2 and isn't given back until the module is unloaded.

## Conformance

There is no official test suite for WebP encoders. `test/conformance.py` uses the 131 files that [libwebp tests its decoder with](https://chromium.googlesource.com/webm/libwebp-test-data): it decodes each, encodes the pixels at every effort with and without `--blend`, and compares what dwebp and FFmpeg read back. Further decoders can be added as arguments. All 786 encodings pass with libwebp, FFmpeg, Go's `x/image/webp` and Rust's `image-webp`.

## How it works

1. Use a palette if there are at most 256 colours.
2. Split the picture into copies and single pixels with a quick search.
3. Give each 32-pixel tile that didn't compress well the best of VP8L's predictors, and mix its colours where that saves bits.
4. Split again, now with measured prices. Pictures that are mostly copies get the cheapest split, photos a greedy one.
5. Sort tiles into up to 32 groups that share Huffman codes.

Small pictures are first encoded several ways on a few rows, and the best way is used for the whole.
