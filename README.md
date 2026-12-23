# 🩸 bwebp

**Lossless WebP, rewritten in [Blood](https://github.com/anomalyco/blood).** Yes, really. It's 7× faster than libwebp on full-screen screenshots, its files are smaller, and it needs less than half the memory.

libwebp's slowest setting took **146 seconds** to squeeze our 14 test pictures. bwebp's took **3.5 seconds** and landed within 0.7% of the size. We checked that one twice.

- **120 KB of WebAssembly**, with no imports. The libwebp build we raced is 281 KB.
- **Every pixel survives.** 786 encodings of libwebp's own test files, read back by four independent decoders: 786 correct.
- **MIT licensed.** Fork it, ship it, feed it screenshots.

## The numbers

14 pictures of 3024 × 1964 pixels, encoded in WebKit on an M2 Max. Eleven are real web pages, from code to maps to photo galleries, and three are synthetic. The opponent is libwebp's WebAssembly build without SIMD.

| | Time | Size |
| --- | --- | --- |
| **bwebp, effort 0** | **1.3 s** | **17.5 MB** |
| libwebp, method 0, quality 0 (its fastest) | 2.1 s | 25.9 MB |
| **bwebp, effort 1** (default) | **2.2 s** | **16.4 MB** |
| **bwebp, effort 2** | **3.9 s** | **16.2 MB** |
| libwebp, method 2, quality 55 | 15.6 s | 16.8 MB |

One picture at a time, with bwebp's default against method 2, quality 55:

| Picture | bwebp | libwebp | |
| --- | --- | --- | --- |
| Documentation page | 93 ms, 150 KB | 1,376 ms, 186 KB | **14.8× faster, 19% smaller** |
| Photo gallery | 308 ms, 2,511 KB | 2,432 ms, 2,530 KB | **7.9× faster** |
| Map | 336 ms, 5,592 KB | 2,822 ms, 5,584 KB | **8.4× faster** |
| Code page | 83 ms, 106 KB | 225 ms, 106 KB | **2.7× faster** |
| Encyclopedia article | 165 ms, 278 KB | 300 ms, 298 KB | **1.8× faster, 7% smaller** |
| Book page, dense text | 129 ms, 172 KB | 191 ms, 181 KB | **1.5× faster, 5% smaller** |

WebAssembly memory after one picture, in a fresh module:

| Picture | bwebp, effort 2 | libwebp, method 2 |
| --- | --- | --- |
| Code page | **50 MB** | 180 MB |
| Photo gallery | **82 MB** | 216 MB |
| Map | **114 MB** | 259 MB |

And the native builds, with everything turned up:

| | Time | Size |
| --- | --- | --- |
| **bwebp, effort 2** | **3.5 s** | 16.2 MB |
| libwebp 1.6.0, method 6, quality 100 | 146 s | 16.1 MB |

### Where libwebp still gets us

- **Small pictures.** On libwebp's 131 test files, most of them under 400 pixels wide, effort 2 makes smaller files on 114 but usually takes longer. Effort 1 is quicker on about half of them, and makes larger files on 58. The differences are mostly a few milliseconds and 1 to 3%; the worst file is 14% larger at effort 1 and 5% at effort 2.
- **Pure noise.** Our synthetic noise picture comes out 0.5% larger at effort 2 and 2% at effort 1.
- **Everything else WebP does.** bwebp only encodes lossless stills. No lossy, no animation, no decoding.

## Try it

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh      # dist/bwebp and dist/bwebp.wasm
dist/bwebp [--blend] [--effort=0|1|2] WIDTH HEIGHT IN.rgba OUT.webp
```

`IN.rgba` holds plain RGBA bytes.

- `--effort`: 0 is the quickest, 1 the default, and 2 makes the smallest files.
- `--blend`: fully transparent pixels lose their hidden color, which makes animation frames smaller.

### In the browser

```js
const { instance } = await WebAssembly.instantiate(bytes, {});
const e = instance.exports;
e.__wasm_call_ctors();

function encode(rgba, width, height, exact = true, effort = 1) {
  const room = rgba.length + 65536;
  const at = e.blood_alloc(room, 16) >>> 0;
  if (!at) throw new Error('Out of memory');
  new Uint8Array(e.memory.buffer).set(rgba, at);
  // Works in the buffer you hand it and leaves the result there.
  const size = e.bwebp_encode(at, room, width, height, exact ? 1 : 0, effort) >>> 0;
  const stream = new Uint8Array(e.memory.buffer).slice(at, at + size);
  e.blood_free(at, room);
  return stream; // the payload of a VP8L chunk
}
```

You get a bare VP8L bitstream, ready to go into an animation frame. To make it a `.webp` file, add the RIFF and `VP8L` headers.

WebAssembly memory never shrinks. If you encode rarely, drop the instance afterwards and make a new one next time.

## Does it really work?

We didn't want to take our own word for it either.

```sh
blood test                                  # unit tests
python3 test/roundtrip.py dist/bwebp        # 2,412 encodings, decoded with dwebp
python3 test/conformance.py dist/bwebp DIR  # libwebp's own test files
```

There's no official test suite for WebP encoders, so we borrowed the one for decoders: the [131 files libwebp tests itself with](https://chromium.googlesource.com/webm/libwebp-test-data). `conformance.py` decodes each one, encodes it again at every effort, with and without `--blend`, and compares what comes back from dwebp and FFmpeg. You can add more decoders as arguments. All 786 encodings pass with libwebp, FFmpeg, Go's `x/image/webp` and Rust's `image-webp`.

The tests need `dwebp`, `cwebp`, `webpinfo` and `ffmpeg`.

## How it's this fast

Mostly by not doing work that won't pay off.

1. **Up to 256 colors?** Use a palette.
2. **Find the photos.** Tiles where hardly any pixel repeats its neighbor skip the search for copies, which is where encoders burn most of their time on photos.
3. **Predict only what needs it.** Each 32-pixel tile that didn't compress well gets the best of VP8L's predictors, picked with SIMD, and has its colors decorrelated if that saves bits.
4. **Search once, decide often.** Pages made of repeats record every possible copy once, then pick the cheapest combination again and again as the prices get more accurate.
5. **Share Huffman codes.** Tiles are sorted into up to 32 groups that code well together.

Small pictures get several plans tried on a few rows, and the best plan does the whole picture.

## Before you bet the company on it

Blood is an early pre-release, and so is bwebp. Pin the compiler version, run the tests, and tell us about any picture that comes out wrong or larger than it should.

## License

[MIT](LICENSE)
