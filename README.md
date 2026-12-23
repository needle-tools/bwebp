# bwebp

A fast lossless WebP encoder for screenshots, written in [Blood](https://github.com/anomalyco/blood). It runs natively and as a 90 KB WebAssembly module with no imports.

## Build

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh                                  # dist/bwebp and dist/bwebp.wasm
blood test                                  # unit tests
python3 test/roundtrip.py dist/bwebp        # 744 pictures, decoded with libwebp's dwebp
```

## Use

```sh
dist/bwebp WIDTH HEIGHT IN.rgba OUT.webp
```

`IN.rgba` holds plain RGBA bytes. `--blend` as the first argument lets fully transparent pixels lose their hidden colour, which makes animation frames smaller.

From JavaScript:

```js
const { instance } = await WebAssembly.instantiate(bytes, {});
const e = instance.exports;
e.__wasm_call_ctors();

function encode(rgba, width, height, exact = true) {
  const room = width * height * 5 + 65536;
  const from = e.blood_alloc(rgba.length, 16) >>> 0;
  const to = e.blood_alloc(room, 16) >>> 0;
  if (!from || !to) throw new Error('Out of memory');
  new Uint8Array(e.memory.buffer).set(rgba, from);
  const size = e.bwebp_encode(from, rgba.length, width, height, exact ? 1 : 0, to, room) >>> 0;
  const stream = new Uint8Array(e.memory.buffer).slice(to, to + size);
  e.blood_free(from, rgba.length);
  e.blood_free(to, room);
  return stream; // the payload of a VP8L chunk
}
```

The result is a bare VP8L bitstream. It still needs its `VP8L` chunk header and a RIFF header to be a file.

## Speed

3024 × 1964 pixels in WebKit on an M2 Max, against libwebp's WebAssembly build without SIMD at method 2, quality 55:

| Picture | bwebp | libwebp |
| --- | --- | --- |
| Code page | 51 ms, 110 KB | 250 ms, 106 KB |
| Dark code page | 52 ms, 122 KB | 244 ms, 116 KB |
| Encyclopedia article | 103 ms, 291 KB | 294 ms, 298 KB |
| Documentation page | 56 ms, 155 KB | 1,383 ms, 186 KB |
| Book page, dense text | 79 ms, 183 KB | 198 ms, 181 KB |
| Photo gallery | 386 ms, 2,623 KB | 2,488 ms, 2,530 KB |
| Map | 673 ms, 5,752 KB | 2,768 ms, 5,584 KB |

libwebp's method 0 at quality 0 is faster on photos and maps (209 and 220 ms), with files 9 to 16% larger than bwebp's.

## How it works

1. Split the picture into copies and single pixels with a quick search.
2. Give each 32-pixel tile that didn't compress well the best of VP8L's predictors.
3. Split again, now with measured prices. Pictures that are mostly copies get the cheapest split; noisy ones get a greedy search with one step of lookahead.
4. Sort 64-pixel tiles into up to 16 groups that share Huffman codes.

It doesn't use VP8L's colour palettes or its cross-colour transform.
