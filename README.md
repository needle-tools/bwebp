# 🩸 bwebp

bwebp is a WebP encoder and decoder written from scratch in [Blood](https://github.com/anomalyco/blood). The command-line tool reads and writes lossless, lossy and animated images with alpha. The encoder also runs in the browser as WebAssembly.

At its default setting, lossless files are as small as libwebp's and encode 12× faster. Other settings trade file size for speed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/frontier-dark.svg">
  <img src="docs/frontier-light.svg" alt="Lossless speed against file size for the settings of bwebp, Blood’s image package and libwebp.">
</picture>

## Usage

### Command line

Building requires Blood 0.0.19 and, for WebAssembly, `wasm-ld`.

```sh
./build.sh   # dist/bwebp, dist/bwebp.wasm and dist/bwebp.js
dist/bwebp [OPTIONS] WIDTH HEIGHT IN.rgba OUT.webp
dist/bwebp decode IN.webp OUT.rgba
```

`IN.rgba` holds plain RGBA bytes, one frame after the other.

| Option | |
| --- | --- |
| `--quality=80` | Lossy, from 0 to 100. Lossless if left out |
| `--effort=0` | Fastest |
| `--effort=0.5` | Fast. Lossless only, the same as `0` for lossy |
| `--effort=1` | Default |
| `--effort=2` | Smallest files |
| `--threads=4` | For large images and animations. The output is identical for any number of threads |
| `--frames=20 --ms=100` | Number of frames, and the duration of each in milliseconds |
| `--blend` | Discards the color of fully transparent pixels, for smaller lossless files |

### JavaScript

```js
import { load } from './bwebp.js';

const bwebp = await load(); // fetches bwebp.wasm next to it
const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);

const lossless = bwebp.encode(data, width, height);
const fastest = bwebp.encode(data, width, height, { effort: 0 });
const lossy = bwebp.encode(data, width, height, { quality: 80 });

const film = bwebp.animate(width, height, { quality: 80 });
film.add(data, 100); // milliseconds
film.add(nextFrame, 100);
const animated = film.finish();
```

Each result is a complete `.webp` file as a `Uint8Array`. WebAssembly memory never shrinks, so if you only encode now and then, drop the encoder afterwards and load it again.

## Encoding techniques

- **Lossless, fastest:** samples a few rows to choose a palette or one predictor for the whole image, then encodes in a single pass.
- **Lossless, other settings:** palettes for up to 256 colors, a predictor per tile chosen with SIMD, and an LZ77 search that keeps all matches, so several parses can be compared without searching again. Tiles with similar statistics share Huffman codes.
- **Lossy:** estimates all ten 4×4 predictors at once with SIMD and runs full rate-distortion on the best few. Quantization is adaptive, coarser in busy areas and finer in flat ones.
- **Animation:** crops each frame to the changed rectangle, and either keeps unchanged pixels transparent or encodes them again, whichever is smaller.
- **Decoding:** lossless, lossy, alpha and animation, bit-exact with libwebp.

## Benchmarks

Ran on Apple M2 Max, on one thread unless noted. Speed and size are relative to libwebp's default setting. Tables show totals, diagrams the average image.

### Lossless encoding

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/everyone-dark.svg">
  <img src="docs/everyone-light.svg" alt="Lossless speed against file size for eleven encoders at their fastest and default settings.">
</picture>

| Encoder | Written in | Setting | Speed | Size |
| :-- | :-- | :-- | --: | --: |
| **bwebp** | Blood | fastest | 135× | +11% |
| image-webp | Rust | – | 69× | +30% |
| Blood's `image` package | Blood | – | 63× | +18% |
| **bwebp** | Blood | fast | 27× | +6% |
| libwebp | C | fastest | 13× | +18% |
| **bwebp** | Blood | default | 12× | −2% |
| go-webp | Go | fastest | 9.4× | +16% |
| akazwz/webp | Go | fastest | 9.1× | +9% |
| webp-rust | Rust | fastest | 8.5× | +116% |
| zenwebp | Rust | fastest | 4.9× | +12% |
| **bwebp** | Blood | smallest | 3.7× | −2% |
| oxideav-webp | Rust | fastest | 3.2× | +9% |
| webp-go-pure | Go | fastest | 3.0× | +10% |
| zenwebp | Rust | default | 1.3× | 0% |
| akazwz/webp | Go | default | 1.2× | 0% |
| libwebp | C | default | 1× | 0% |
| go-webp | Go | default | 0.89× | 0% |
| ImageSharp | C# | fastest | 0.80× | +7% |
| nativewebp | Go | fastest | 0.58× | +15% |
| nativewebp | Go | default | 0.56× | +15% |
| ImageSharp | C# | default | 0.44× | 0% |
| webp-go-pure | Go | default | 0.40× | +3% |
| oxideav-webp | Rust | default | 0.38× | +3% |
| webp-rust | Rust | default | 0.08× | +4% |
| libwebp | C | smallest | 0.04× | −3% |

The same diagram with one standard deviation in both directions, for bwebp, Blood's `image` package and libwebp:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/frontier-ranges-dark.svg">
  <img src="docs/frontier-ranges-light.svg" alt="Lossless speed against file size with one standard deviation in both directions.">
</picture>

#### File size by image type

At its default setting, bwebp is tuned to match libwebp's file size on all kinds of images. Blood's `image` package trades file size for speed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/kinds-dark.svg">
  <img src="docs/kinds-light.svg" alt="Lossless file size by kind of image against libwebp’s default, for bwebp and Blood’s image package.">
</picture>

bwebp and libwebp, both at their default setting:

| Images | Count | Speed | Size | Faster on | Over 10% larger on |
| :-- | --: | --: | --: | --: | --: |
| Large photos | 14 | 20× | −3.1% | 100% | 0% |
| Photos, CLIC | 41 | 19× | −0.8% | 100% | 0% |
| Photos, Tecnick | 100 | 19× | −1.4% | 100% | 0% |
| Photos, Kodak | 24 | 14× | +0.1% | 100% | 0% |
| Photos, Wikipedia | 49 | 15× | −1.1% | 100% | 0% |
| Grey photos and relief maps | 20 | 13× | −0.8% | 100% | 0% |
| Cut-out photos with alpha | 187 | 16× | +1.7% | 100% | 4% |
| Web pages | 13 | 18× | −3.0% | 100% | 0% |
| App screenshots | 88 | 10× | −1.4% | 100% | 2% |
| Game screenshots | 618 | 8.9× | −2.6% | 100% | 8% |
| Game textures | 1,350 | 7.5× | −0.9% | >99% | 2% |
| Photo and plant textures | 80 | 13× | +1.6% | 100% | 2% |
| Maps and comics | 8 | 11× | +1.0% | 100% | 0% |
| Science | 50 | 9.1× | −0.3% | 100% | 14% |
| Charts | 75 | 5.9× | −0.7% | 100% | 16% |
| Scanned text | 38 | 2.1× | −3.3% | 100% | 0% |
| Icons, 512 px | 213 | 12× | +3.8% | 100% | 27% |
| Icons, 64 px | 213 | 7.1× | +1.9% | 100% | 4% |
| Emoji, 618 px | 96 | 1.7× | −0.8% | 99% | 2% |
| Emoji, 72 px | 96 | 1.8× | +1.5% | 98% | 0% |
| Pixel art, 32 px | 201 | 2.7× | −0.7% | 99% | 1% |
| PngSuite test files | 149 | 5.6× | −4.6% | 100% | 5% |
| **All** | **3,723** | 12× | −1.1% | >99% | 5% |

The images are the [QOI benchmark suite](https://qoiformat.org/benchmark/) and the sets listed in [`bench/heldout.py`](bench/heldout.py).

### Lossy encoding

Sizes are compared at the same visual quality, measured with [SSIMULACRA 2](https://github.com/cloudinary/ssimulacra2). The images are 69 photos, textures, game screenshots and web pages from the QOI suite.

| Encoder | Setting | Speed | Size |
| :-- | :-- | --: | --: |
| **bwebp** | fastest | 7.5× | −2% |
| **bwebp** | default | 5.0× | −6% |
| libwebp | fastest | 3.3× | +24% |
| **bwebp** | smallest | 3.2× | −7% |
| akazwz/webp | fastest | 2.5× | +4% |
| go-webp | fastest | 2.4× | +17% |
| image-webp | – | 2.0× | +165% |
| zenwebp | fastest | 1.9× | +16% |
| webp-go-pure | fastest | 1.9× | +25% |
| oxideav-webp | fastest | 1.6× | +19% |
| ImageSharp | fastest | 1.4× | +24% |
| go-webp | default | 1.2× | 0% |
| libwebp | default | 1× | 0% |
| zenwebp | default | 0.90× | −6% |
| webp-go-pure | default | 0.71× | +6% |
| oxideav-webp | default | 0.67× | +4% |
| akazwz/webp | default | 0.66× | −2% |
| libwebp | smallest | 0.53× | −4% |
| ImageSharp | default | 0.13× | +1% |

image-webp is compared on the images where it reaches the same quality. webp-rust 0.5.0 is not listed, because some of its lossy files are damaged. nativewebp and Blood's `image` package only write lossless files.

### Animation encoding

#### Lossless animation

| Encoder | Setting | GIFs, speed | GIFs, size | Scrolling, speed | Scrolling, size |
| :-- | :-- | --: | --: | --: | --: |
| **bwebp** | fastest | 16× | +17% | 50× | +31% |
| akazwz/webp | fastest | 2.6× | +40% | 8.8× | +15% |
| **bwebp** | default | 2.2× | −1% | 9.8× | −8% |
| libwebp | fastest | 2.1× | +25% | 7.7× | +30% |
| zenwebp | fastest | 1.6× | +56% | 9.8× | +3% |
| **bwebp** | smallest | 0.69× | −3% | 4.6× | −11% |
| oxideav-webp | fastest | 0.43× | +39% | 2.4× | +4% |
| libwebp | default | 1× | 0% | 1× | 0% |
| ImageSharp | fastest | 0.54× | +43% | 1.8× | +1% |
| zenwebp | default | 0.58× | +34% | 1.4× | −8% |
| akazwz/webp | default | 0.47× | +2% | 1.3× | −7% |
| nativewebp | fastest | 0.24× | +174% | 0.94× | +39% |
| ImageSharp | default | 0.25× | +34% | 0.72× | −8% |
| nativewebp | default | 0.19× | +172% | 0.92× | +39% |

#### Lossy animation

Sizes are compared at the same visual quality.

| Encoder | Setting | GIFs, speed | GIFs, size | Scrolling, speed | Scrolling, size |
| :-- | :-- | --: | --: | --: | --: |
| **bwebp** | fastest | 4.6× | −2% | 4.6× | −17% |
| **bwebp** | default | 3.6× | −4% | 3.8× | −19% |
| libwebp | fastest | 2.5× | +27% | 2.5× | +29% |
| **bwebp** | smallest | 1.9× | −5% | 2.5× | −19% |
| akazwz/webp | fastest | 1.9× | +1% | 2.0× | −9% |
| zenwebp | fastest | 1.7× | +23% | 1.8× | −3% |
| ImageSharp | fastest | 1.3× | +31% | 1.6× | +3% |
| oxideav-webp | fastest | 1.0× | +12% | 1.5× | −16% |
| zenwebp | default | 0.91× | 0% | 1.1× | −21% |
| libwebp | default | 1× | 0% | 1× | 0% |
| akazwz/webp | default | 0.46× | −5% | 0.50× | −20% |
| oxideav-webp | default | 0.32× | +4% | 0.56× | −21% |
| ImageSharp | default | 0.15× | +4% | 0.19× | −17% |

### WebAssembly encoding

Compared with libwebp's WebAssembly build with SIMD, from `@jsquash/webp`, both at their default setting:

| | WebKit | Chrome |
| :-- | --: | --: |
| Lossless | 9.8× | 10× |
| Lossy, quality 75 | 4.2× | 4.5× |

### Multithreaded encoding

Wall-clock time compared with libwebp with its own threading enabled:

| | 1 thread | 4 threads |
| :-- | --: | --: |
| Lossless, fast (libwebp `-m 0`) | 2.8× | 4.3× |
| Lossless, default | 23× | 38× |
| Lossless GIFs, default | 2.2× | 7.8× |
| Lossy, fastest (libwebp `-m 0`) | 2.2× | 5.2× |
| Lossy, default | 4.9× | 14× |
| Lossy, smallest (libwebp `-m 6`) | 6.3× | 19× |

The fastest lossless setting always uses one thread for still images.

### Decoding

| | 1 thread | 4 threads |
| :-- | --: | --: |
| Lossless | 2.3× | 2.8× |
| Lossy | 1.2× | 1.7× |

### Adversarial images

Synthetic images that are hard for an encoder's heuristics, including ours:

|  |  | libwebp, default | bwebp, default | bwebp, fastest | Blood's package |
| :-- | :-- | --: | --: | --: | --: |
| <img src="docs/hard/tiled-288.png" width="96" alt="A photo tiled 3 × 3, 288 px"> | A photo tiled 3 × 3, 288 px | 18.0 KB | 16.5 KB | **15.6 KB** | 16.1 KB |
| <img src="docs/hard/tiled-291.png" width="96" alt="The same, 291 px"> | The same, 291 px | 59.5 KB | 16.7 KB | **15.8 KB** | 139 KB |
| <img src="docs/hard/noise-tile.png" width="96" alt="A small tile of noise, repeated"> | A small tile of noise, repeated | **1.8 KB** | 1.9 KB | 2.0 KB | 6.0 KB |
| <img src="docs/hard/xor.png" width="96" alt="Position as brightness, x ^ y"> | Position as brightness, `x ^ y` | 2.9 KB | **2.8 KB** | 7.9 KB | 10.2 KB |
| <img src="docs/hard/dither.png" width="96" alt="Black and white dither"> | Black and white dither | **5.7 KB** | 7.5 KB | 10.7 KB | 11.8 KB |
| <img src="docs/hard/shuffled.png" width="96" alt="Smooth shapes in 256 shuffled colors"> | Smooth shapes in 256 shuffled colors | **321 KB** | 323 KB | 668 KB | 728 KB |
| <img src="docs/hard/grey-ramp.png" width="96" alt="A plain grey gradient"> | A plain grey gradient | 0.8 KB | 2.2 KB | **0.7 KB** | **0.7 KB** |
| <img src="docs/hard/stripes.png" width="96" alt="Noisy stripes, each row shifted"> | Noisy stripes, each row shifted | 60.5 KB | **58.2 KB** | 961 KB | 268 KB |
| <img src="docs/hard/weave.png" width="96" alt="A short pattern, shifted row by row"> | A short pattern, shifted row by row | 14.3 KB | 13.0 KB | 64.2 KB | **5.0 KB** |

Blood's `image` package samples the image for repetition before it searches for matches. On the tiled photo, a few pixels more or less decide whether it finds any:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/tiles-dark.svg">
  <img src="docs/tiles-light.svg" alt="File size of the same tiled photo at 137 sizes, for bwebp and Blood’s image package.">
</picture>

[`test/adversarial.py`](test/adversarial.py) has more of these. bwebp doesn't pass all of them yet.

## Development process

Claude Opus 5.6 wrote bwebp in Claude Code in less than a day, directed by a person at Needle. For these diagrams, we rebuilt old versions from the git history and ran them all on the same images.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/lossless-dark.svg">
  <img src="docs/lossless-light.svg" alt="Speed and file size of the lossless encoder over tokens written.">
</picture>

1. **Initial version.** The first version was tuned and tested on 14 of our own images, and compared with a libwebp build without SIMD. On a public benchmark, the results didn't hold up:

   | | Our 14 images | Public benchmark |
   | :-- | --: | --: |
   | First version | 6×, +1% | 7.4×, +6.4% |
   | First README | 7×, −2% | 3.9×, +1.8% |

2. **Public benchmark.** We switched to the QOI suite and native libwebp with SIMD. Icons, cut-outs, game textures and GIFs all needed fixes, and bwebp lost most of its early speed.
3. **Incremental optimization.** Several rounds of optimization changed very little, and the agent reported that no large improvement was left.
4. **Parallel subagents.** Four new subagents each got one part of the codec and the goal to make it 5× faster. They replaced the core data layouts, and most of today's speed comes from that round.
5. **Adversarial testing.** Another subagent collected new images and generated patterns to break bwebp. It found oversized grey photos and emoji, and wrong transparency in animations.
6. **Comparison with other encoders.** Blood's own encoder was faster than bwebp. A subagent studied it and wrote the setting that is now the fastest. After that, we added all the other encoders to the benchmark.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/others-dark.svg">
  <img src="docs/others-light.svg" alt="Speed of the lossy encoder and both decoders over tokens written.">
</picture>

### Recommendations

- Find more test data, ideally a benchmark that others have built over years.
- Don't trust the agent when it says it's done. Check what it compared against.
- Don't trust your initial test data. The agent will tune for exactly that.
- Let another agent find adversarial data.

## Testing

```sh
blood test
python3 test/roundtrip.py dist/bwebp        # lossless
python3 test/lossy.py dist/bwebp            # lossy and animation
python3 test/conformance.py dist/bwebp DIR  # libwebp's test files, read back with dwebp and FFmpeg
python3 test/decode.py dist/bwebp DIR       # decoder against libwebp
python3 test/fuzz.py dist/bwebp DIR         # damaged files
python3 test/adversarial.py LIBRARY
node test/js.mjs
```

They need `dwebp`, `cwebp`, `webpinfo`, `ffmpeg`, Python with NumPy and Pillow, and Node.

## Running the benchmarks

```sh
python3 -I bench/testdata.py fetch DIR   # all test images, about 2 GB
bench/others/build.sh OUT                # the other encoders, needs cargo, go and dotnet
blood build bwebp.file_into --release --opt 3 --emit cdylib -o libbwebp.dylib
cc -O2 bench/frontier.c -o frontier $(pkg-config --cflags --libs libwebp libpng)
find DIR/qoi-suite -name '*.png' | ./frontier ./libbwebp.dylib:1 OUT/rs.dylib:100 libwebp:4:75 > results.tsv
```

| | |
| --- | --- |
| [`bench/frontier.c`](bench/frontier.c) | Lossless images |
| [`bench/lossy.py`](bench/lossy.py) | Lossy images |
| [`bench/films.c`](bench/films.c), [`bench/films.py`](bench/films.py) | Lossless and lossy animations |
| [`bench/wasm.mjs`](bench/wasm.mjs) | WebAssembly in WebKit and Chrome |
| [`docs/`](docs) | Results and the scripts for the diagrams |

[`bench/gifs.tsv`](bench/gifs.tsv) credits the authors of the GIFs.

## Project status

Blood is an early pre-release, and so is bwebp. Pin the compiler version, run the tests, and please open an issue for any image that comes out wrong or larger than it should.

## License

[MIT](LICENSE), © Needle Tools GmbH.
