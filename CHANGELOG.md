# Changelog

## 2026-12-25 – One WebAssembly module for several workers

### Added

- `load()` in `bwebp.js` also takes a compiled `WebAssembly.Module`. Compile it once and share it with your workers to encode on several cores in the browser.

## 2026-12-23 – A WebP encoder and decoder written in Blood

### Added

- Lossless encoder, 12× faster than libwebp at the same file size. Four effort settings go from fastest to smallest files.
- Lossy encoder with alpha and adaptive quantization, for smaller files than libwebp at the same visual quality.
- Lossless and lossy animations. Each frame stores only the area that changed.
- Decoder for lossless, lossy and animated files, bit-exact with libwebp.
- Multithreading for large images and animations. The output is identical for any number of threads.
- `bwebp` command-line tool for encoding and decoding.
- WebAssembly build of the encoder with a small JavaScript module, for images and animations in the browser.
