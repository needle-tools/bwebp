# 🩸 bwebp

**A WebP encoder and decoder written from scratch in [Blood](https://github.com/anomalyco/blood).** Lossless, lossy, alpha and animation, as a command-line tool, with the encoder also as 330 KB of WebAssembly with no imports.

Against libwebp 1.6.0, both native, both on one thread, both at their default effort:

| | Time | File size |
| --- | --- | --- |
| **Lossless**, 2,847 pictures | **10.9× faster** | **0.7% smaller** |
| **Lossy**, 275 pictures | **5.0× faster** | **7.7% smaller** at the same visual quality |

Yes, we rewrote a 15-year-old C library in a language that is at version 0.0.19. It went better than it had any right to.

## Lossless

The pictures are the [QOI benchmark suite](https://qoiformat.org/benchmark/): 2,848 PNGs of photos, icons, textures, game screenshots and web pages, 1.3 gigapixels in total. One web page is taller than WebP allows, so 2,847 count. Every bwebp file was decoded with libwebp and compared with the original, and all of them match.

| | Processor time | Total size |
| --- | --- | --- |
| **bwebp, effort 0** | **22 s** | 105.0% |
| libwebp `-m 0 -q 0`, its fastest | 43 s | 119.2% |
| **bwebp, effort 1** (default) | **52 s** | **99.3%** |
| **bwebp, effort 2** | **197 s** | **98.4%** |
| libwebp `-m 4 -q 75` (default) | 563 s | 100% |

At the default effort, bwebp was faster on every single picture. libwebp's slowest setting, `-m 6 -q 100`, only ran on every 20th picture: 569 s for 143 pictures. Effort 2 took 9 s for the same ones, with files 2.5% larger.

It depends a lot on the picture. This is effort 1 against libwebp's default:

| Pictures | | Time | Size |
| --- | --- | --- | --- |
| Photos, Tecnick | 100 | **17.7× faster** | **−1.4%** |
| Web pages | 13 | **16.7× faster** | **−2.9%** |
| Cut-out photos with alpha | 187 | **15.5× faster** | +1.6% |
| Plant textures | 60 | **14.7× faster** | +1.5% |
| Photos, Wikipedia | 49 | **14.1× faster** | **−1.1%** |
| Photos, Kodak | 24 | **13.7× faster** | 0.0% |
| Icons, 512 px | 213 | **11.4× faster** | +3.7% |
| Photo textures | 20 | **9.0× faster** | +1.8% |
| Game screenshots | 618 | **8.0× faster** | **−2.5%** |
| Game textures, three packs | 1,350 | **7.8× faster** | **−1.1%** |
| Icons, 64 px | 213 | **7.3× faster** | +2.2% |

## Lossy

Smaller files are easy if nobody looks at them, so sizes are compared at the same [SSIMULACRA 2](https://github.com/cloudinary/ssimulacra2) score. The 275 pictures are the suite's photos and photo textures, every eighth game screenshot and the web pages up to 4,000 pixels tall, each at four qualities.

| bwebp | Size against `cwebp -m 4` (default) | Size against `cwebp -m 6` (slowest) |
| --- | --- | --- |
| effort 0 | **−2.7%** | +1.4% |
| **effort 1** (default) | **−7.7%** | **−3.7%** |
| effort 2 | **−8.4%** | **−4.5%** |

| At quality 75 | Processor time |
| --- | --- |
| **bwebp, effort 0** | **3.0 s** |
| **bwebp, effort 1** | **4.6 s** |
| libwebp `-m 0` | 6.2 s |
| **bwebp, effort 2** | **7.3 s** |
| libwebp `-m 4` | 22.9 s |
| libwebp `-m 6` | 43.9 s |

Two things to know. We tuned bwebp for SSIMULACRA 2, using 26 pictures from the same suite, and libwebp wasn't tuned for it. By PSNR, the older and blunter measure, those 26 came out about 1% smaller, not 8%, when we last measured it on an earlier version. And the same quality number doesn't mean the same quality in both encoders.

## Animation

Frames store only what changed, losslessly or not. libwebp's `WebPAnimEncoder` is the opponent, at method 4 and quality 75. The set is small: 12 GIFs from Wikimedia Commons, up to 60 frames each, and 14 recordings we made by scrolling through the suite's web pages.

| Effort 1 | Time | Size |
| --- | --- | --- |
| GIFs, lossless | **2.4× faster** | **−1.5%** |
| GIFs, lossy | **3.7× faster** | **−8.4%** |
| Scrolling, lossless | **9.9× faster** | **−8.3%** |
| Scrolling, lossy | **3.7× faster** | **−6.4%** |

## In the browser

Here the opponent is libwebp's WebAssembly build with SIMD, from `@jsquash/webp`, on every 20th picture of the suite.

| 143 pictures | WebKit | Chrome | Size |
| --- | --- | --- | --- |
| **bwebp, lossless, effort 1** | **2.7 s** | **2.5 s** | 40.8 MB |
| libwebp, lossless, method 4 | 24.4 s | 25.2 s | 40.5 MB |
| **bwebp, lossy, quality 75** | **1.3 s** | **1.2 s** | 3.7 MB |
| libwebp, lossy, quality 75 | 5.9 s | 5.7 s | 4.1 MB |

Sizes are from WebKit; Chrome's are within 2%. For lossless, bwebp was faster on 138 of the 143 pictures in WebKit and all of them in Chrome.

## With more threads

`--threads` splits large lossy pictures, and the frames of any animation. Files are the same with any number of threads. This is waiting time, on a busy 12-core Mac, with libwebp's own threading on. It hardly helps libwebp here.

| | bwebp, 1 thread | bwebp, 4 threads | libwebp `-mt` |
| --- | --- | --- | --- |
| Lossy, effort 0 against `-m 0` | 8.6 ms | **3.5 ms** | 19.3 ms |
| Lossy, effort 1 against `-m 4` | 13.6 ms | **4.8 ms** | 67.6 ms |
| Lossy, effort 2 against `-m 6` | 21.6 ms | **7.1 ms** | 136.5 ms |
| 12 lossless GIFs, effort 1 against method 4 | 1.50 s | **0.44 s** | 3.72 s |

Lossy times are for one picture, on average over 35. Lossless stills use one thread.

## Where libwebp still wins

- **Large grey pictures, lossless.** Scans and height maps with at most 256 shades can come out more than 50% larger. An agent we sent looking for trouble found this one within minutes, and it's next on the list.
- **Lossless size on icons, cut-outs and some textures.** 1.5 to 4% smaller than effort 1. Over all pictures, it makes the smaller file for 1,234 and bwebp for 1,608.
- **Some lossless GIFs.** It made the smaller file for 7 of the 12, though bwebp's are smaller in total.
- **A few small pictures in WebKit.** 5 of 143 were quicker with libwebp.
- **Age.** libwebp has been through more than a decade of other people's pictures. bwebp hasn't.

## How we got here

An AI agent (Claude Opus 5.6 in Claude Code) wrote all of bwebp in about ten hours, breaks included, and 1.5 million tokens, while a person kept asking annoying questions. The questions turned out to matter most, so here's the whole ride, including the parts where we were wrong.

We went back, rebuilt 34 versions from the git history and raced them on the same pictures.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/lossless-dark.svg">
  <img src="docs/lossless-light.svg" alt="Speed and file size of the lossless encoder over tokens written. Speed goes from 7 to 12 times libwebp's, falls to about 3.5 while files shrink from 109% to 100% of libwebp's size, then climbs back to 10 times.">
</picture>

**1. The first version was amazing. On 14 pictures.** After 37 minutes it was "finished". An hour later it had a README full of numbers from the same 14 pictures. This is how both hold up on 143 pictures from a public suite:

| What we said | Pictures | Speed | Size | On the public suite |
| --- | --- | --- | --- | --- |
| "Finished" | 14 | 6× faster | 1% larger | 7.4× faster, **6.4% larger** |
| First README | 14 | 7× faster | 2% smaller | **3.9× faster, 1.8% larger** |

Nothing in there was made up. The pictures were just the ones we happened to have, mostly large screenshots, and we had tuned for exactly those. We had also raced a libwebp build without SIMD.

**2. More pictures, less glory.** "14 pictures is way too few" and "isn't that unfair?" led to the 2,848 pictures of the QOI suite and a native libwebp with all its SIMD. Every kind of picture we added found something we were bad at: icons, cut-outs, game textures, GIFs. Fixing file sizes cost most of the early speed.

**3. The wall.** Several rounds of polishing followed. The lossless encoder went from 3.2× to 3.5×, the lossy one from 1.6× to 1.7×, and the lossy decoder was still slower than libwebp. The agent's verdict: no single big win left.

**4. "Make it 5× faster."** So the first agent handed one part each to four fresh ones, with that goal, while noting that it was a stretch. They threw out data layouts that it had only been tuning, and most of the speed in this README is from those two and a half hours. Nothing got 5× faster on one core. But the encoders got about 3× faster, the lossless decoder 2×, and the lossy decoder finally passed libwebp.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/others-dark.svg">
  <img src="docs/others-light.svg" alt="Speed of the lossy encoder and both decoders over tokens written. All three hardly move at first and then climb: the lossy encoder from 1.7 to 5.3 times libwebp's speed, the lossless decoder from 1.1 to 2.3, the lossy decoder from 0.8 to 1.2.">
</picture>

**5. Check their work, too.** Merging what the agents made broke the lossy decoder, and the full benchmark showed that our most thorough setting had stopped making smaller files than the default. The tests and the suite caught both.

What we'd tell anyone doing this:

- **Find more test data.** Then find more. Benchmarks other people built over years are full of things you didn't think of.
- **Don't trust the agent.** It says "finished" when its own tests pass. Ask what it compared with, on what, and whether that's fair. Ours raced a libwebp without SIMD until someone asked.
- **Don't trust your first test data either.** You picked it, so it has your blind spots, and the agent tunes for exactly that.
- **Let an agent look for data that breaks it.** One that wants to prove the first one wrong, not one that wants to be done.
- **Measure what you give up.** Being 12× faster was easy while the files were 10% larger.
- **When it's stuck, start fresh and ask for too much.** Four new agents with a silly goal got further than more polishing. They also wrote more tokens than everything before them, so it wasn't free.

The numbers are in [`docs/history.tsv`](docs/history.tsv), from every 20th picture of the suite for lossless files and decoding, and every 8th of the 275 lossy ones. Each is against libwebp in the same run, on one thread at default settings. Tokens are what the agents wrote. They also read about 210 million, nearly all of it the same context again from a cache.

## Try it

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh   # dist/bwebp, dist/bwebp.wasm and dist/bwebp.js
dist/bwebp [--quality=0..100] [--effort=0|1|2] [--threads=COUNT] [--blend] [--frames=COUNT] [--ms=TIME] WIDTH HEIGHT IN.rgba OUT.webp
```

`IN.rgba` holds plain RGBA bytes, one frame after the other.

- `--quality`: makes the file lossy. Without it, every pixel survives.
- `--effort`: 0 is the quickest, 1 the default, 2 makes the smallest files.
- `--threads`: up to 4 for large lossy pictures and any number for the frames of an animation, 1 by default. The file is the same.
- `--frames` and `--ms`: how many frames there are and how long each is shown.
- `--blend`: lossless pictures lose the hidden color of fully transparent pixels, which makes them smaller.

In JavaScript:

```js
import { load } from './bwebp.js';

const bwebp = await load(); // fetches bwebp.wasm next to it
const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);

const lossless = bwebp.encode(data, width, height);
const lossy = bwebp.encode(data, width, height, { quality: 80 });

const film = bwebp.animate(width, height, { quality: 80 });
film.add(data, 100); // milliseconds
film.add(nextFrame, 100);
const animated = film.finish();
```

All three are complete `.webp` files as `Uint8Array`. WebAssembly memory never shrinks, so if you encode rarely, drop the encoder afterwards and load it again next time.

## Tests

```sh
blood test
python3 test/roundtrip.py dist/bwebp        # 2,412 lossless pictures, from 1 pixel to 16,384 wide
python3 test/lossy.py dist/bwebp            # 480 lossy stills and animations
python3 test/conformance.py dist/bwebp DIR  # libwebp's own test files
node test/js.mjs
```

There is no official test suite for WebP encoders. `conformance.py` takes the [131 files libwebp tests its decoder with](https://chromium.googlesource.com/webm/libwebp-test-data), encodes each one again in six ways and compares what dwebp and FFmpeg read back. It accepts more decoders as arguments, and all 786 files also pass with Go's `x/image/webp` and Rust's `image-webp`.

The tests need `dwebp`, `cwebp`, `webpinfo`, `ffmpeg`, Python with NumPy and Pillow, and Node.

## Run the benchmarks yourself

Everything above comes from the scripts in [`bench/`](bench), on an M2 Max. Native times are processor time in one process, with libwebp's NEON code on.

```sh
blood build bwebp.file_into --release --opt 3 --emit cdylib -o libbwebp.dylib
cc -O2 bench/lossless.c -o lossless $(pkg-config --cflags --libs libwebp libpng) libbwebp.dylib -Wl,-rpath,.
find images -name '*.png' | ./lossless > results.tsv && python3 bench/lossless.py results.tsv
```

`bench/lossy.c` with `bench/lossy.py`, `bench/animation.c` and `bench/wasm.mjs` say at the top how to use them.

## How it works

**Lossless.** Up to 256 colors become a palette. Otherwise bwebp finds the tiles that behave like photos and doesn't waste time looking for copies there, picks predictors with SIMD, and records every possible copy once so it can choose the cheapest combination several times over. Tiles that code well together share Huffman codes.

**Lossy.** Ten predictors for a 4×4 block are guessed at together, one per SIMD lane, and the best few are tried for real. Every level is weighed by what it costs against how visible its error is, and busy areas get coarser steps than flat ones, because that's where errors hide.

**Animation.** Each frame is cut to the rectangle that changed. Inside it, bwebp either leaves unchanged pixels alone or stores them again, whichever is smaller.

**Decoding.** `bwebp decode IN.webp OUT.rgba` reads lossless, lossy, alpha and animated files. All of libwebp's 131 test files come out pixel for pixel like libwebp's own, and 3,000 deliberately damaged files were decoded or refused without a crash (`test/decode.py`, `test/fuzz.py`). On every 20th picture of the suite, lossless files take 0.43 times libwebp's processor time and lossy ones 0.83 times. None of the lossless files is slower; a few lossy ones tie. `decode_wide` gives the same pixels with the help of more threads. With four, and libwebp's own threads on, it takes 0.6 times as long for lossy files and 0.36 times for lossless ones, by the clock.

## Before you bet the company on it

Blood is an early pre-release, and so is bwebp. Pin the compiler version, run the tests, and open an issue for any picture that comes out wrong or larger than it should. We collect those.

## License

[MIT](LICENSE), © Needle Tools GmbH.
