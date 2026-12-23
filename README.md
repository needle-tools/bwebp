# 🩸 bwebp

**A WebP encoder and decoder written from scratch in [Blood](https://github.com/anomalyco/blood).** Lossless, lossy, alpha and animation, for the command line and the browser.

At its default setting, bwebp makes lossless files as small as libwebp's in less than a tenth of the time. At its fastest, no other WebP encoder we could find keeps up.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/frontier-dark.svg">
  <img src="docs/frontier-light.svg" alt="Lossless speed against file size for the settings of bwebp, Blood’s image package and libwebp. bwebp’s settings are faster than libwebp’s at similar or smaller sizes.">
</picture>

Yes, we rewrote a 15-year-old C library in a language that is at version 0.0.19. It went better than it had any right to.

## Try it

You need Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh   # dist/bwebp, dist/bwebp.wasm and dist/bwebp.js
dist/bwebp [OPTIONS] WIDTH HEIGHT IN.rgba OUT.webp
dist/bwebp decode IN.webp OUT.rgba
```

`IN.rgba` holds plain RGBA bytes, one frame after the other.

| Option | |
| --- | --- |
| `--quality=80` | From 0 to 100. Makes the file lossy. Without it, every pixel survives. |
| `--effort=1` | Speed against file size, see below. |
| `--threads=4` | For large pictures and animations. The file is the same with any number of threads. |
| `--frames=20 --ms=100` | How many frames there are, and how many milliseconds each is shown. |
| `--blend` | Drops the hidden color of fully transparent pixels, for smaller lossless files. |

| `--effort` | Good for |
| --- | --- |
| `0`, fastest | Screenshots, previews, caches: anything someone is waiting for |
| `0.5`, fast | Lossless files that are a bit smaller, still very quickly. The same as `0` for lossy ones |
| `1`, default | Everything else |
| `2`, smallest | Files that are encoded once and downloaded often |

In JavaScript:

```js
import { load } from './bwebp.js';

const bwebp = await load(); // fetches bwebp.wasm next to it
const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);

const lossless = bwebp.encode(data, width, height);
const quick = bwebp.encode(data, width, height, { effort: 0 });
const lossy = bwebp.encode(data, width, height, { quality: 80 });

const film = bwebp.animate(width, height, { quality: 80 });
film.add(data, 100); // milliseconds
film.add(nextFrame, 100);
const animated = film.finish();
```

Each result is a complete `.webp` file as a `Uint8Array`. The WebAssembly module has no imports. Its memory never shrinks, so if you encode rarely, drop the encoder afterwards and load it again next time.

## How it works

**Fastest lossless.** A few rows decide between a palette and one predictor for the whole picture. After that, every pixel is read and written once.

**Other lossless settings.** Up to 256 colors become a palette. Otherwise bwebp skips the search for copies in tiles that behave like photos, picks predictors with SIMD, and records every possible copy once, so it can compare combinations without searching again. Tiles that code well together share Huffman codes.

**Lossy.** Ten predictors for a 4×4 block are estimated together, one per SIMD lane, and the best few are tried for real. Busy areas get coarser steps than flat ones, because errors are harder to see there.

**Animation.** Each frame is cut to the rectangle that changed. Inside it, unchanged pixels are left alone or stored again, whichever is smaller.

**Decoding.** Lossless, lossy, alpha and animated files, with the same pixels as libwebp.

## How we got here

An AI agent (Claude Opus 5.6 in Claude Code) wrote bwebp in less than a day, while a person kept asking annoying questions. The questions mattered most. We later rebuilt old versions from the git history and raced them on the same pictures, so here is what really happened, including the parts where we were wrong.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/lossless-dark.svg">
  <img src="docs/lossless-light.svg" alt="Speed and file size of the lossless encoder over tokens written. Speed starts high, falls while files shrink to libwebp’s size, then climbs back.">
</picture>

**1. The first version was amazing, on our own pictures.** It was tuned and tested on the same handful of screenshots, against a libwebp build without SIMD. On a public benchmark, the claims fell apart:

| Tested on | Claimed speed | Claimed size | Speed on the public suite | Size on the public suite |
| --- | --- | --- | --- | --- |
| "Finished", 14 pictures | 6× libwebp | +1% | 7.4× | **+6.4%** |
| First README, 14 pictures | 7× libwebp | −2% | **3.9×** | **+1.8%** |

**2. More pictures, less glory.** Then came the [QOI benchmark suite](https://qoiformat.org/benchmark/) and a native libwebp with all its SIMD. Every new kind of picture exposed a weakness, and fixing file sizes cost most of the early speed.

**3. The wall.** Several rounds of polishing brought almost nothing. The agent's verdict: no big win left.

**4. "Make it 5× faster."** Four fresh agents got one part each and that goal. They replaced data layouts the first agent had only been tuning. Nobody reached 5×, but most of today's speed comes from this step.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/others-dark.svg">
  <img src="docs/others-light.svg" alt="Speed of the lossy encoder and both decoders over tokens written. All three hardly move at first and then climb.">
</picture>

**5. Someone who wants you to fail.** Another fresh agent had to prove that bwebp isn't good. It collected pictures from places we had never used and bred patterns that broke our assumptions. It found bloated grey photos and emoji, and animations with wrong transparency. Fixing those made bwebp a little slower, and better.

**6. "Where do we still lose?"** A list of the losing cases led straight to the causes: small pictures paid for memory they never used, and flat ones were searched twice.

**7. The one in the box.** "Have you ever compared to Blood's own WebP library?" We hadn't, and it was much faster than us. A fresh agent studied it and wrote what is now the fastest setting. Only then did we look for every other encoder. We should have started there.

What we'd tell anyone doing this:

- **Find more test data.** Then find more. Benchmarks other people built over years are full of things you didn't think of.
- **Don't trust the agent.** It says "finished" when its own tests pass. Ask what it compared with, on what, and whether that's fair.
- **Don't trust your first test data either.** You picked it, so it has your blind spots.
- **Let an agent look for data that breaks it.** One that wants to prove the first one wrong.
- **Look for all the competition,** not just the famous one.
- **When it's stuck, start fresh and ask for too much.**
- **Then ask where it loses.** A list of losing cases is easier to work on than a goal.

[`docs/history.tsv`](docs/history.tsv) has the numbers behind the diagrams.

## Benchmarks

Times are processor time on one thread of an M2 Max unless a table says otherwise. Every lossless file was decoded and compared with the original.

| Pictures | |
| --- | --- |
| Public suite | 2,847 from the [QOI benchmark](https://qoiformat.org/benchmark/). bwebp was tuned on part of it |
| From elsewhere | 876 in 14 sets, listed in [`bench/heldout.py`](bench/heldout.py). Collected later to find weaknesses, which were then fixed |
| Animations | 12 GIFs from Wikimedia Commons and 14 recordings of scrolling web pages |

### Lossless, by encoder

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/everyone-dark.svg">
  <img src="docs/everyone-light.svg" alt="Lossless speed against file size for eleven encoders. bwebp’s fastest setting is the fastest of all.">
</picture>

All 3,723 pictures, each encoder at its fastest setting:

| Encoder | Time | Total size against libwebp's default | Files over twice as large as with libwebp's default |
| --- | --- | --- | --- |
| **bwebp, fastest** | **11 s** | **111%** | **1%** |
| [`image-webp`](https://github.com/image-rs/image-webp) (Rust) | 21 s | 128% | 32% |
| Blood's `image` package | 24 s | 118% | 6% |
| libwebp `-m 0 -q 0` | 119 s | 119% | 13% |

<details>
<summary>All eleven encoders at their fastest and default settings, on 693 random pictures</summary>

| Encoder | Written in | Setting | Megapixels a second | Size against libwebp's default |
| --- | --- | --- | --- | --- |
| **bwebp** | Blood | fastest | 187 | 116% |
| image-webp | Rust | only one | 133 | 175% |
| Blood's `image` package | Blood | only one | 103 | 131% |
| **bwebp** | Blood | fast | 55 | 109% |
| libwebp | C | `-m 0 -q 0` | 28 | 142% |
| **bwebp** | Blood | default | 22 | 99% |
| go-webp | Go | `0` | 20 | 121% |
| webp-rust | Rust | `0` | 20 | 169% |
| akazwz/webp | Go | fastest | 19 | 114% |
| zenwebp | Rust | `0` | 17 | 114% |
| oxideav-webp | Rust | `0` | 7.0 | 110% |
| webp-go-pure | Go | `0` | 6.4 | 120% |
| zenwebp | Rust | `4` | 4.9 | 100% |
| **bwebp** | Blood | smallest | 4.8 | 96% |
| libwebp | C | `-m 4` | 4.2 | 100% |
| akazwz/webp | Go | default | 3.6 | 99% |
| go-webp | Go | `6` | 3.5 | 100% |
| ImageSharp | C# | `0` | 3.1 | 107% |
| nativewebp | Go | `0` | 2.1 | 147% |
| ImageSharp | C# | `4` | 1.8 | 100% |
| nativewebp | Go | `4` | 1.6 | 151% |
| oxideav-webp | Rust | `4` | 1.0 | 99% |
| webp-go-pure | Go | `6` | 0.8 | 111% |
| webp-rust | Rust | `6` | 0.4 | 104% |
| libwebp | C | `-m 6 -q 100` | 0.06 | 95% |

</details>

More detail: [with ranges](docs/frontier-ranges-light.svg), [by kind of picture](docs/frontier-kinds-light.svg), [variation in speed](docs/spread-speed-light.svg) and [in file size](docs/spread-size-light.svg).

### Lossless, by kind of picture

At the default setting, bwebp is tuned to match libwebp's file sizes for every kind of picture. Blood's package has a single setting, which trades file size for speed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/kinds-dark.svg">
  <img src="docs/kinds-light.svg" alt="Lossless file size by kind of picture against libwebp’s default. bwebp stays close to it for every kind, Blood’s image package is larger for all of them.">
</picture>

bwebp against libwebp, both at their default setting:

| Pictures | Count | Time | Total size | Faster on | Over 10% larger on |
| --- | --- | --- | --- | --- | --- |
| Large photos | 14 | **20× faster** | **−3.1%** | 100% | 0% |
| Photos, CLIC | 41 | **19× faster** | **−0.8%** | 100% | 0% |
| Photos, Tecnick | 100 | **19× faster** | **−1.4%** | 100% | 0% |
| Photos, Kodak | 24 | **14× faster** | +0.1% | 100% | 0% |
| Photos, Wikipedia | 49 | **15× faster** | **−1.1%** | 100% | 0% |
| Grey photos and relief maps | 20 | **13× faster** | **−0.8%** | 100% | 0% |
| Cut-out photos with alpha | 187 | **16× faster** | +1.7% | 100% | 4% |
| Web pages | 13 | **18× faster** | **−3.0%** | 100% | 0% |
| App screenshots | 88 | **10× faster** | **−1.4%** | 100% | 2% |
| Game screenshots | 618 | **8.9× faster** | **−2.6%** | 100% | 8% |
| Game textures | 1,350 | **7.5× faster** | **−0.9%** | >99% | 2% |
| Photo and plant textures | 80 | **13× faster** | +1.6% | 100% | 2% |
| Maps and comics | 8 | **11× faster** | +1.0% | 100% | 0% |
| Science | 50 | **9.1× faster** | **−0.3%** | 100% | 14% |
| Charts | 75 | **5.9× faster** | **−0.7%** | 100% | 16% |
| Scanned text | 38 | **2.1× faster** | **−3.3%** | 100% | 0% |
| Icons, 512 px | 213 | **12× faster** | +3.8% | 100% | 27% |
| Icons, 64 px | 213 | **7.1× faster** | +1.9% | 100% | 4% |
| Emoji, 618 px | 96 | **1.7× faster** | **−0.8%** | 99% | 2% |
| Emoji, 72 px | 96 | **1.8× faster** | +1.5% | 98% | 0% |
| Pixel art, 32 px | 201 | **2.7× faster** | **−0.7%** | 99% | 1% |
| PngSuite test files | 149 | **5.6× faster** | **−4.6%** | 100% | 5% |
| **All** | **3,723** | **12× faster** | **−1.1%** | >99% | 5% |

### Lossy

File sizes are compared at the same visual quality, measured with [SSIMULACRA 2](https://github.com/cloudinary/ssimulacra2). bwebp is tuned for that measure and libwebp isn't. By PSNR, the difference was much smaller when we last measured it.

| 275 photos, textures, game screenshots and web pages | Time at quality 75 | Size against libwebp's default | Size against libwebp's slowest |
| --- | --- | --- | --- |
| **bwebp, fastest** | **3.4 s** | **−3.0%** | +1.1% |
| **bwebp, default** | **5.1 s** | **−7.7%** | **−3.7%** |
| **bwebp, smallest** | **7.8 s** | **−8.4%** | **−4.5%** |
| libwebp `-m 0`, fastest | 6.7 s | | |
| libwebp `-m 4`, default | 24.1 s | 0% | |
| libwebp `-m 6`, slowest | 46.2 s | | 0% |

### Animation

Lossless, with every encoder we found that can write it:

| Encoder | 12 GIFs, time | 12 GIFs, size against libwebp's default | 14 scrolling pages, time | 14 scrolling pages, size against libwebp's default |
| --- | --- | --- | --- | --- |
| **bwebp, fastest** | **0.3 s** | 117% | **1.0 s** | 131% |
| **bwebp, default** | **1.9 s** | 99% | **5.1 s** | 92% |
| akazwz/webp, fastest | 1.6 s | 140% | 5.7 s | 115% |
| zenwebp, fastest | 2.7 s | 156% | 5.1 s | 103% |
| libwebp, fastest | 2.0 s | 125% | 6.5 s | 130% |
| **bwebp, smallest** | **6.1 s** | 97% | **11.0 s** | 89% |
| oxideav-webp, fastest | 9.8 s | 139% | 20.7 s | 104% |
| ImageSharp, fastest | 7.8 s | 143% | 27.3 s | 101% |
| zenwebp, default | 7.2 s | 134% | 36.6 s | 92% |
| akazwz/webp, default | 9.0 s | 102% | 37.5 s | 93% |
| libwebp, default | 4.2 s | 100% | 50.1 s | 100% |
| nativewebp, fastest | 17.4 s | 274% | 53.4 s | 139% |
| nativewebp, default | 22.4 s | 272% | 54.7 s | 139% |
| ImageSharp, default | 16.8 s | 134% | 69.9 s | 92% |

Lossy, at quality 75:

| Default setting | Time against libwebp | Size against libwebp |
| --- | --- | --- |
| GIFs | **3.6× faster** | **−8.4%** |
| Scrolling | **3.7× faster** | **−6.4%** |

### In the browser

Against libwebp's WebAssembly build with SIMD, from `@jsquash/webp`, both at their default setting:

| 143 pictures | WebKit | Chrome | Size |
| --- | --- | --- | --- |
| **bwebp, lossless** | **2.5 s** | **2.5 s** | 40.9 MB |
| libwebp, lossless | 24.6 s | 25.9 s | 40.5 MB |
| **bwebp, lossy, quality 75** | **1.4 s** | **1.3 s** | 3.7 MB |
| libwebp, lossy, quality 75 | 5.9 s | 5.9 s | 4.1 MB |

### With more threads

Waiting time, with libwebp's own threading on:

| Average time | bwebp, 1 thread | bwebp, 4 threads | libwebp, `-mt` |
| --- | --- | --- | --- |
| Large photo, lossless, fast (libwebp: `-m 0`) | 142 ms | **94 ms** | 401 ms |
| Large photo, lossless, default | 216 ms | **131 ms** | 4,954 ms |
| Picture, lossy, fastest | 8.9 ms | **3.7 ms** | 19.3 ms |
| Picture, lossy, default | 13.9 ms | **4.9 ms** | 68.2 ms |
| Picture, lossy, smallest (libwebp: `-m 6`) | 21.9 ms | **7.1 ms** | 137.8 ms |
| 12 lossless GIFs, default | 1.68 s | **0.47 s** | 3.68 s |

Lossless stills at the fastest setting always use one thread.

### Decoding

| 143 pictures | Time against libwebp, 1 thread | Time against libwebp, 4 threads |
| --- | --- | --- |
| Lossless | **0.43×** | **0.36×** |
| Lossy | **0.84×** | **0.6×** |

### Adversarial cases

These pictures are made to break an encoder's shortcuts. They break ours too: the fastest setting guesses from a few rows, and guesses wrong for the last two patterns.

|  | What it is | libwebp, default | bwebp, default | bwebp, fastest | Blood's package |
| --- | --- | --- | --- | --- | --- |
| <img src="docs/hard/tiled-288.png" width="96" alt="A photo tiled 3 × 3, 288 px"> | A photo tiled 3 × 3, 288 px | 18.0 KB | 16.5 KB | **15.6 KB** | 16.1 KB |
| <img src="docs/hard/tiled-291.png" width="96" alt="The same, 291 px"> | The same, 291 px | 59.5 KB | 16.7 KB | **15.8 KB** | 139 KB |
| <img src="docs/hard/noise-tile.png" width="96" alt="A small tile of noise, repeated"> | A small tile of noise, repeated | **1.8 KB** | 1.9 KB | 2.0 KB | 6.0 KB |
| <img src="docs/hard/xor.png" width="96" alt="Position as brightness, x ^ y"> | Position as brightness, `x ^ y` | 2.9 KB | **2.8 KB** | 7.9 KB | 10.2 KB |
| <img src="docs/hard/dither.png" width="96" alt="Black and white dither"> | Black and white dither | **5.7 KB** | 7.5 KB | 10.7 KB | 11.8 KB |
| <img src="docs/hard/shuffled.png" width="96" alt="Smooth shapes in 256 shuffled colors"> | Smooth shapes in 256 shuffled colors | **321 KB** | 323 KB | 668 KB | 728 KB |
| <img src="docs/hard/grey-ramp.png" width="96" alt="A plain grey gradient"> | A plain grey gradient | 0.8 KB | 2.2 KB | **0.7 KB** | **0.7 KB** |
| <img src="docs/hard/stripes.png" width="96" alt="Noisy stripes, each row shifted"> | Noisy stripes, each row shifted | 60.5 KB | **58.2 KB** | 961 KB | 268 KB |
| <img src="docs/hard/weave.png" width="96" alt="A short pattern, shifted row by row"> | A short pattern, shifted row by row | 14.3 KB | 13.0 KB | 64.2 KB | **5.0 KB** |

For the tiled photo, a few pixels make the difference. Blood's package checks a few places for repeats and skips the search if it doesn't find enough, so a slightly different width decides whether it notices the tiles:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/tiles-dark.svg">
  <img src="docs/tiles-light.svg" alt="File size of the same tiled photo at 137 sizes. bwebp grows smoothly. Blood’s image package jumps between bwebp’s size and several times as much.">
</picture>

[`test/adversarial.py`](test/adversarial.py) has many more of these, each with a limit for time and size. bwebp doesn't pass all of them yet.

### Where other encoders are the better choice

- **The smallest lossless files:** libwebp at `-m 6 -q 100`, if you can wait.
- **Tiny pictures:** libwebp is quicker on a few emoji and pieces of pixel art.
- **Other formats:** Blood's `image` package reads and writes much more than WebP.
- **Trust:** libwebp has seen more than a decade of other people's pictures. bwebp hasn't.

## Run it yourself

```sh
blood test
python3 test/roundtrip.py dist/bwebp        # lossless pictures of all shapes and sizes
python3 test/lossy.py dist/bwebp            # lossy stills and animations
python3 test/conformance.py dist/bwebp DIR  # libwebp's own test files, checked with other decoders
python3 test/adversarial.py LIBRARY         # some of these still fail
node test/js.mjs
```

The tests need `dwebp`, `cwebp`, `webpinfo`, `ffmpeg`, Python with NumPy and Pillow, and Node. `test/decode.py` and `test/fuzz.py` check the decoder against libwebp and with damaged files.

For the benchmarks, this fetches every picture from where it was published, about 2 GB:

```sh
python3 -I bench/testdata.py fetch DIR
```

Then, for example, bwebp against libwebp at their default settings:

```sh
blood build bwebp.file_into --release --opt 3 --emit cdylib -o libbwebp.dylib
cc -O2 bench/frontier.c -o frontier $(pkg-config --cflags --libs libwebp libpng)
find DIR/qoi-suite -name '*.png' | ./frontier ./libbwebp.dylib:1 libwebp:4:75 > results.tsv
```

| | |
| --- | --- |
| [`bench/others/build.sh`](bench/others/build.sh) | Builds the other encoders. Needs cargo, go and dotnet |
| [`bench/frontier.c`](bench/frontier.c) | Races any of them on still pictures |
| [`bench/films.c`](bench/films.c), [`bench/animation.c`](bench/animation.c) | Lossless animations with every encoder, and lossy ones with libwebp |
| [`bench/lossy.c`](bench/lossy.c), [`bench/lossy.py`](bench/lossy.py) | Lossy files at the same visual quality |
| [`bench/wasm.mjs`](bench/wasm.mjs) | In the browser |
| [`docs/`](docs) | Results as `.tsv` and the scripts that draw the diagrams |

[`bench/gifs.tsv`](bench/gifs.tsv) says who made the GIFs.

## Before you bet the company on it

Blood is an early pre-release, and so is bwebp. Pin the compiler version, run the tests, and open an issue for any picture that comes out wrong or larger than it should. We collect those.

## License

[MIT](LICENSE), © Needle Tools GmbH.
