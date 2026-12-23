# 🩸 bwebp

**A WebP encoder and decoder written from scratch in [Blood](https://github.com/anomalyco/blood).** Lossless, lossy, alpha and animation, as a command-line tool, with the encoder also as 460 KB of WebAssembly with no imports.

Against libwebp 1.6.0, both native, both on one thread, both at their default effort:

| | Time | File size |
| --- | --- | --- |
| **Lossless**, 2,847 pictures | **10.8× faster** | **0.7% smaller** |
| **Lossy**, 275 pictures | **4.7× faster** | **7.7% smaller** at the same visual quality |

In a hurry? The fastest lossless setting is **about twice as fast as any other WebP encoder we could find**, in C, Rust, Go, C# or Blood, and its files are smaller than those of the two that come close.

Yes, we rewrote a 15-year-old C library in a language that is at version 0.0.19. It went better than it had any right to.

## Lossless

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/frontier-dark.svg">
  <img src="docs/frontier-light.svg" alt="Lossless speed against file size for every setting of bwebp, Blood’s image package and libwebp. bwebp’s four settings are the lowest and furthest right, except for libwebp’s slowest setting, which makes files about 2% smaller.">
</picture>

Further right is faster, further down is smaller. These are 693 pictures picked at random from everything below. [With ranges](docs/frontier-ranges-light.svg), [by kind of picture](docs/frontier-kinds-light.svg), and how much [speed](docs/spread-speed-light.svg) and [size](docs/spread-size-light.svg) vary from picture to picture.

The full set starts with the [QOI benchmark suite](https://qoiformat.org/benchmark/): 2,848 PNGs of photos, icons, textures, game screenshots and web pages, 1.3 gigapixels in total. One web page is taller than WebP allows, so 2,847 count. Every bwebp file was decoded with libwebp and compared with the original, and all of them match.

| | Processor time | Total size |
| --- | --- | --- |
| **bwebp, effort 0.5** | **27 s** | 104.9% |
| libwebp `-m 0 -q 0`, its fastest | 51 s | 119.2% |
| **bwebp, effort 1** (default) | **62 s** | **99.3%** |
| **bwebp, effort 2** | **194 s** | **98.5%** |
| libwebp `-m 4 -q 75` (default) | 675 s | 100% |

Effort 0 is much faster still and [has its own race](#against-every-other-encoder). At the default effort, bwebp was faster on 2,843 of the 2,847. libwebp's slowest setting, `-m 6 -q 100`, only ran on every 20th picture: 650 s for 143 pictures. Effort 2 took 9 s for the same ones, with files 2.6% larger.

It depends a lot on the picture. This is effort 1 against libwebp's default:

| Pictures | | Time | Size |
| --- | --- | --- | --- |
| Photos, Tecnick | 100 | **17.8× faster** | **−1.4%** |
| Web pages | 13 | **16.9× faster** | **−3.0%** |
| Cut-out photos with alpha | 187 | **14.7× faster** | +1.7% |
| Plant textures | 60 | **14.0× faster** | +1.4% |
| Photos, Kodak | 24 | **12.8× faster** | +0.1% |
| Photos, Wikipedia | 49 | **12.7× faster** | **−1.1%** |
| Icons, 512 px | 213 | **10.3× faster** | +3.8% |
| Photo textures | 20 | **8.6× faster** | +1.8% |
| Game screenshots | 618 | **7.9× faster** | **−2.6%** |
| Icons, 64 px | 213 | **7.4× faster** | +1.9% |
| Game textures, three packs | 1,350 | **7.3× faster** | **−0.9%** |

### On pictures from elsewhere

bwebp was tuned on pictures from that suite, so of course it does well there. These 876 in 14 other sets came later. The first race on them found real problems, which the last round of work fixed, so they aren't completely fresh anymore either. `bench/heldout.py` lists the sources. Effort 1 against libwebp's default again:

| Pictures | | Time | Size | Quicker on | Over 10% larger |
| --- | --- | --- | --- | --- | --- |
| Large photos | 14 | **20× faster** | **−3.1%** | 14 | 0 |
| Photos, CLIC | 41 | **17× faster** | **−0.8%** | 41 | 0 |
| Large grey photos | 15 | **12× faster** | **−0.8%** | 15 | 0 |
| Comic pages | 3 | **11× faster** | +0.8% | 3 | 0 |
| Maps | 5 | **10× faster** | +1.0% | 5 | 0 |
| Grey relief maps | 5 | **9× faster** | **−0.7%** | 5 | 0 |
| App screenshots | 88 | **8× faster** | **−1.4%** | 88 | 2 |
| Science | 50 | **8× faster** | **−0.3%** | 50 | 7 |
| PngSuite | 149 | **5.8× faster** | **−4.6%** | 149 | 8 |
| Charts | 75 | **4.4× faster** | **−0.7%** | 69 | 12 |
| Pixel art, 32 px | 201 | **3.6× faster** | **−0.7%** | 201 | 2 |
| Emoji, 72 px | 96 | **2.3× faster** | +1.5% | 93 | 0 |
| Scanned text | 38 | **1.9× faster** | **−3.3%** | 38 | 0 |
| Emoji, 618 px | 96 | **1.5× faster** | **−0.8%** | 95 | 2 |
| **All** | **876** | **13× faster** | **−1.9%** | **866** | **33** |

The total time is mostly about the large pictures.

### Against every other encoder

libwebp isn't the only WebP encoder, so we looked for all the others that don't just wrap it: Blood's own `image` package, four in Rust, four in Go and one in C#. Every one of them made correct files.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/everyone-dark.svg">
  <img src="docs/everyone-light.svg" alt="Lossless speed against file size for eleven encoders. bwebp’s fastest setting is the furthest right, followed by image-webp and Blood’s image package, both with larger files. All others take at least six times as long as it does.">
</picture>

Three of them are in a class of their own for speed. Here they are on all 3,723 pictures, the suite and the ones from elsewhere, with sizes against libwebp's default:

| At their fastest | Processor time | Total size | Files over twice as large |
| --- | --- | --- | --- |
| **bwebp, effort 0** | **11 s** | **110.6%** | **39** |
| [`image-webp`](https://github.com/image-rs/image-webp) (Rust) | 21 s | 128.3% | 1,201 |
| Blood's `image` package | 24 s | 117.6% | 218 |
| libwebp `-m 0 -q 0` | 119 s | 119.4% | 493 |

Effort 0 was faster and smaller than Blood's package on 3,135 of them, and than `image-webp` on 3,027.

It's lossless only: at effort 0, lossy pictures get what they always got. And speed isn't everything these packages are for. Blood's comes with the language, reads and writes many more formats, and has a single quick method. Compared at everyone's default instead, that shows ([how often](docs/misses-light.svg)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/kinds-dark.svg">
  <img src="docs/kinds-light.svg" alt="Lossless file size by kind of picture against libwebp’s default. bwebp is between 95 and 104 percent everywhere, Blood’s image package between 109 for color photos and 184 for icons.">
</picture>

And sometimes it shows a lot. Before looking for repeats, Blood's package samples 2,048 places and gives up if it finds too few. So we tiled one photo 3 × 3 and made it a little larger each time. At 285 pixels wide, its file is 134 KB, at 288 it's 16 KB, and at 291 it's 139 KB:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/tiles-dark.svg">
  <img src="docs/tiles-light.svg" alt="File size of the same tiled photo at 137 sizes. bwebp grows smoothly from 8 to 62 KB. Blood’s image package jumps between bwebp’s size and up to 8.6 times as much.">
</picture>

We made that picture to show this. With the check switched off, the jumps are gone, but its worst real pictures stay just as large, so those have another reason.

## Lossy

Smaller files are easy if nobody looks at them, so sizes are compared at the same [SSIMULACRA 2](https://github.com/cloudinary/ssimulacra2) score. The 275 pictures are the suite's photos and photo textures, every eighth game screenshot and the web pages up to 4,000 pixels tall, each at four qualities.

| bwebp | Size against `cwebp -m 4` (default) | Size against `cwebp -m 6` (slowest) |
| --- | --- | --- |
| effort 0 | **−3.0%** | +1.1% |
| **effort 1** (default) | **−7.7%** | **−3.7%** |
| effort 2 | **−8.4%** | **−4.5%** |

| At quality 75 | Processor time |
| --- | --- |
| **bwebp, effort 0** | **3.4 s** |
| **bwebp, effort 1** | **5.1 s** |
| libwebp `-m 0` | 6.7 s |
| **bwebp, effort 2** | **7.8 s** |
| libwebp `-m 4` | 24.1 s |
| libwebp `-m 6` | 46.2 s |

Two things to know. We tuned bwebp for SSIMULACRA 2, using 26 pictures from the same suite, and libwebp wasn't tuned for it. By PSNR, the older and blunter measure, those 26 came out about 1% smaller, not 8%, when we last measured it on an earlier version. And the same quality number doesn't mean the same quality in both encoders.

## Animation

Frames store only what changed, losslessly or not. libwebp's `WebPAnimEncoder` is the opponent, at method 4 and quality 75. The set is small: 12 GIFs from Wikimedia Commons, up to 60 frames each, and 14 recordings we made by scrolling through the suite's web pages.

| Effort 1 | Time | Size |
| --- | --- | --- |
| GIFs, lossless | **2.2× faster** | **−1.4%** |
| GIFs, lossy | **3.6× faster** | **−8.4%** |
| Scrolling, lossless | **9.8× faster** | **−8.3%** |
| Scrolling, lossy | **3.7× faster** | **−6.4%** |

## In the browser

Here the opponent is libwebp's WebAssembly build with SIMD, from `@jsquash/webp`, on every 20th picture of the suite.

| 143 pictures | WebKit | Chrome | Size |
| --- | --- | --- | --- |
| **bwebp, lossless, effort 1** | **2.5 s** | **2.5 s** | 40.9 MB |
| libwebp, lossless, method 4 | 24.6 s | 25.9 s | 40.5 MB |
| **bwebp, lossy, quality 75** | **1.4 s** | **1.3 s** | 3.7 MB |
| libwebp, lossy, quality 75 | 5.9 s | 5.9 s | 4.1 MB |

Sizes are from WebKit; Chrome's are within 2%. For lossless, bwebp was faster on all 143 pictures in both.

## With more threads

`--threads` splits all but small pictures, and the frames of any animation. Files are the same with any number of threads. This is waiting time, on a busy 12-core Mac, with libwebp's own threading on. It hardly helps libwebp here.

| | bwebp, 1 thread | bwebp, 4 threads | libwebp `-mt` |
| --- | --- | --- | --- |
| Lossless, effort 0.5 against `-m 0` | 142 ms | **94 ms** | 401 ms |
| Lossless, effort 1 against `-m 4` | 216 ms | **131 ms** | 4,954 ms |
| Lossy, effort 0 against `-m 0` | 8.9 ms | **3.7 ms** | 19.3 ms |
| Lossy, effort 1 against `-m 4` | 13.9 ms | **4.9 ms** | 68.2 ms |
| Lossy, effort 2 against `-m 6` | 21.9 ms | **7.1 ms** | 137.8 ms |
| 12 lossless GIFs, effort 1 against method 4 | 1.68 s | **0.47 s** | 3.68 s |

Lossless pictures at effort 0 always stay on one thread. Lossless times are for one large photo, on average over 14 of up to 39 megapixels, and lossy ones for one picture over 35.

## Where libwebp still wins

- **A few small pictures.** On the pictures from elsewhere, libwebp was quicker on 10 of 876, all charts and emoji and all by less than half a millisecond.
- **Small pictures at effort 2.** It makes smaller files, but there it takes 2 to 4 times as long as libwebp's default. libwebp's own slowest setting takes 18 to 37 times as long as effort 2 there, for files 1 to 2% smaller. In the suite, libwebp's default was quicker for 1,300 of the 2,847, most of them small.
- **Lossless size on icons, cut-outs and some textures.** 1.5 to 4% smaller than effort 1. Over the whole suite, it makes the smaller file for 1,305 pictures and bwebp for 1,529.
- **Pictures made to be hard.** `test/adversarial.py` holds 75 checks on dither, checkerboards, gradients and patterns that a search bred to embarrass us. 27 still fail, all on size. Effort 0 has the worst of them: two files are 11 and 19 times as large as those of libwebp's fastest setting.
- **Some lossless GIFs.** It made the smaller file for 8 of the 12, though bwebp's are smaller in total.
- **Age.** libwebp has been through more than a decade of other people's pictures. bwebp hasn't.

## How we got here

An AI agent (Claude Opus 5.6 in Claude Code) wrote all of bwebp in about 22 hours, breaks included, and 2.2 million tokens, while a person kept asking annoying questions. The questions turned out to matter most, so here's the whole ride, including the parts where we were wrong.

We went back, rebuilt 40 versions from the git history and raced them on the same pictures.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/lossless-dark.svg">
  <img src="docs/lossless-light.svg" alt="Speed and file size of the lossless encoder over tokens written. Speed goes from 7 to 12 times libwebp's, falls to about 3.5 while files shrink from 109% to 100% of libwebp's size, then climbs back to between 10 and 11 times.">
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
  <img src="docs/others-light.svg" alt="Speed of the lossy encoder and both decoders over tokens written. All three hardly move at first and then climb: the lossy encoder from 1.7 to about 5 times libwebp's speed, the lossless decoder from 1.1 to 2.3, the lossy decoder from 0.8 to 1.2.">
</picture>

**5. Check their work, too.** Merging what the agents made broke the lossy decoder, and the full benchmark showed that our most thorough setting had stopped making smaller files than the default. The tests and the suite caught both.

**6. Send someone who wants you to fail.** Everything looked great, so a fresh agent got one job: prove it isn't. It fetched 876 pictures from places we had never used and wrote a search that breeds nasty ones. Speed held up. "About as small or smaller" didn't:

| On the 876 | Before | After |
| --- | --- | --- |
| More than 10% larger than libwebp | 155 | **32** |
| Large grey photos | 38% larger | **0.8% smaller** |
| Emoji, 72 px | 11% larger | **1.5% larger** |
| Quicker than libwebp | **854** | 804 |

It also found lossy animations with wrong transparency, in 41 of 400 random films. libwebp gets 133 of them wrong. Now bwebp gets none wrong. A second fresh agent fixed all this and was also told to make everything 5× faster. It didn't. The suite even got about 4% slower, which is what the fixes cost.

**7. "Where do we still lose?"** Small, flat pictures and GIFs, mostly because of the fixes before. This time nobody asked for a miracle, just for those two. For a 32×32 tile, a third of the time went into clearing a megabyte of memory it never used. And flat pictures were searched carefully twice, although the first search only prepares the second. On the 876, bwebp went from being quicker on 804 to 866, and GIFs got back most of what they had lost.

**8. The one in the box.** "Have you ever compared to Blood's own WebP library?" We hadn't. It was 2.5 times as fast as our fastest setting, and it comes with the language, so who would need ours? Another fresh agent got its source code, a race against it and the goal to be twice as fast. It wrote a new way to encode that decides everything from a few rows and then reads and writes every pixel once. That is effort 0 now, and the old one is 0.5. Only then did we look for every other encoder there is, and found one in Rust that's just as fast as Blood's. We should have started there.

What we'd tell anyone doing this:

- **Find more test data.** Then find more. Benchmarks other people built over years are full of things you didn't think of.
- **Don't trust the agent.** It says "finished" when its own tests pass. Ask what it compared with, on what, and whether that's fair. Ours raced a libwebp without SIMD until someone asked.
- **Don't trust your first test data either.** You picked it, so it has your blind spots, and the agent tunes for exactly that.
- **Let an agent look for data that breaks it.** One that wants to prove the first one wrong, not one that wants to be done.
- **Look for all the competition, not just the famous one.** We raced only libwebp for most of a day while two much faster encoders were a search away.
- **Measure what you give up.** Being 12× faster was easy while the files were 10% larger.
- **When it's stuck, start fresh and ask for too much.** Four new agents with a silly goal got further than more polishing. They also wrote more tokens than everything before them, so it wasn't free.
- **Then ask where it loses.** A list of the losing cases gives an agent more to work with than a goal does.

The numbers are in [`docs/history.tsv`](docs/history.tsv), from every 20th picture of the suite for lossless files and decoding, and every 8th of the 275 lossy ones. Each is against libwebp in the same run, on one thread at default settings. Tokens are what the agents wrote. They also read about 290 million, nearly all of it the same context again from a cache.

## Try it

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh   # dist/bwebp, dist/bwebp.wasm and dist/bwebp.js
dist/bwebp [--quality=0..100] [--effort=0|0.5|1|2] [--threads=COUNT] [--blend] [--frames=COUNT] [--ms=TIME] WIDTH HEIGHT IN.rgba OUT.webp
```

`IN.rgba` holds plain RGBA bytes, one frame after the other.

- `--quality`: makes the file lossy. Without it, every pixel survives.
- `--effort`: 0 is the quickest, 1 the default, 2 makes the smallest files. 0.5 is for lossless pictures and does the same as 0 for lossy ones.
- `--threads`: for large pictures and the frames of an animation, 1 by default. The file is the same.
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
python3 test/roundtrip.py dist/bwebp        # 4,048 lossless pictures, from 1 pixel to 16,384 wide
python3 test/lossy.py dist/bwebp            # 480 lossy stills and animations
python3 test/conformance.py dist/bwebp DIR  # libwebp's own test files
node test/js.mjs
python3 test/adversarial.py LIBRARY         # 75 hard checks, 27 of them still fail
```

There is no official test suite for WebP encoders. `conformance.py` takes the [131 files libwebp tests its decoder with](https://chromium.googlesource.com/webm/libwebp-test-data), encodes each one again in six ways and compares what dwebp and FFmpeg read back. It accepts more decoders as arguments, and all 786 files also pass with Go's `x/image/webp` and Rust's `image-webp`.

The tests need `dwebp`, `cwebp`, `webpinfo`, `ffmpeg`, Python with NumPy and Pillow, and Node.

## Run the benchmarks yourself

Everything above comes from the scripts in [`bench/`](bench), on an M2 Max. Native times are processor time in one process, with libwebp's NEON code on.

This fetches every picture from where it was published, about 2 GB, into a folder of your choice:

```sh
python3 -I bench/testdata.py fetch DIR
```

Then, for the lossless numbers:

```sh
blood build bwebp.file_into --release --opt 3 --emit cdylib -o libbwebp.dylib
cc -O2 bench/lossless.c -o lossless $(pkg-config --cflags --libs libwebp libpng) libbwebp.dylib -Wl,-rpath,.
find DIR/qoi-suite -name '*.png' | ./lossless > results.tsv && python3 bench/lossless.py results.tsv
```

`bench/heldout.py`, `bench/lossy.c` with `bench/lossy.py`, `bench/animation.c` and `bench/wasm.mjs` say at the top how to use them. `bench/testdata.py films DIR` makes the animations, and [`bench/gifs.tsv`](bench/gifs.tsv) says who made the GIFs.

The race against every other encoder needs cargo, go and dotnet too. `bench/others/build.sh` fetches and builds them at the versions we used, and [`bench/frontier.c`](bench/frontier.c) runs them. The results behind the diagrams are in [`docs/frontier.tsv`](docs/frontier.tsv), [`docs/versus.tsv`](docs/versus.tsv) and [`docs/tiles.tsv`](docs/tiles.tsv).

## How it works

**Lossless.** Effort 0 looks at a few rows to choose a palette or one predictor for the whole picture, then reads and writes every pixel once. The others take their time. Up to 256 colors become a palette. Otherwise bwebp finds the tiles that behave like photos and doesn't waste time looking for copies there, picks predictors with SIMD, and records every possible copy once so it can choose the cheapest combination several times over. Tiles that code well together share Huffman codes.

**Lossy.** Ten predictors for a 4×4 block are guessed at together, one per SIMD lane, and the best few are tried for real. Every level is weighed by what it costs against how visible its error is, and busy areas get coarser steps than flat ones, because that's where errors hide.

**Animation.** Each frame is cut to the rectangle that changed. Inside it, bwebp either leaves unchanged pixels alone or stores them again, whichever is smaller.

**Decoding.** `bwebp decode IN.webp OUT.rgba` reads lossless, lossy, alpha and animated files. All of libwebp's 131 test files come out pixel for pixel like libwebp's own, and 3,000 deliberately damaged files were decoded or refused without a crash (`test/decode.py`, `test/fuzz.py`). On every 20th picture of the suite, lossless files take 0.43 times libwebp's processor time and lossy ones 0.84 times. None of the lossless files is slower, and 6 of the 143 lossy ones are. `decode_wide` gives the same pixels with the help of more threads. With four, and libwebp's own threads on, it takes 0.6 times as long for lossy files and 0.36 times for lossless ones, by the clock.

## Before you bet the company on it

Blood is an early pre-release, and so is bwebp. Pin the compiler version, run the tests, and open an issue for any picture that comes out wrong or larger than it should. We collect those.

## License

[MIT](LICENSE), © Needle Tools GmbH.
