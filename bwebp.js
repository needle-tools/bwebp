// WebP encoding with bwebp.wasm. Pixels are RGBA bytes, as in ImageData.

/** Load the encoder from the bytes of bwebp.wasm, a URL, a Response or a compiled `WebAssembly.Module`,
 *  which several workers can share. */
export async function load(source = new URL('bwebp.wasm', import.meta.url)) {
  if (typeof source === 'string' || source instanceof URL) source = await fetch(source);
  if (source instanceof Response) source = await source.arrayBuffer();
  const made = await WebAssembly.instantiate(source, {});
  const wasm = (made.instance ?? made).exports;
  wasm.__wasm_call_ctors();

  // Copy `parts` into the module's memory, let `work` replace them with its result and return that.
  function run(parts, work) {
    const room = parts.reduce((sum, p) => sum + p.length, 65536);
    const at = wasm.blood_alloc(room, 16) >>> 0;
    if (!at) throw new Error('bwebp: out of memory');
    try {
      let to = at;
      for (const p of parts) {
        new Uint8Array(wasm.memory.buffer).set(p, to);
        to += p.length;
      }
      const size = work(at, room) >>> 0;
      return new Uint8Array(wasm.memory.buffer).slice(at, at + size);
    } finally {
      wasm.blood_free(at, room);
    }
  }

  function settings({ quality, effort = 1, exact = true } = {}) {
    if (quality !== undefined && !(quality >= 0 && quality <= 100)) throw new RangeError('bwebp: quality goes from 0 to 100');
    // The module knows the effort between 0 and 1 as 50.
    return [quality === undefined ? 101 : Math.round(quality), effort === 0.5 ? 50 : effort, exact ? 1 : 0];
  }

  function check(rgba, width, height, quality) {
    const limit = quality > 100 ? 16384 : 16383;
    if (!(width > 0 && height > 0 && width <= limit && height <= limit)) throw new RangeError(`bwebp: sides go from 1 to ${limit} pixels`);
    if (rgba.length !== width * height * 4) throw new RangeError('bwebp: the pixels do not fit the size');
  }

  /** Encode a picture as a WebP file. Without a `quality` from 0 to 100 it is lossless. An `effort` of 0
   *  is by far the quickest for that, 0.5 and 1 (the default) make smaller files and 2 the smallest. */
  function encode(rgba, width, height, options) {
    const [quality, effort, exact] = settings(options);
    check(rgba, width, height, quality);
    return run([rgba], (at, room) => wasm.bwebp_file(at, room, width, height, quality, effort, exact));
  }

  /** Start an animated WebP. It plays `loops` times, or forever if that is 0. */
  function animate(width, height, { loops = 0, ...options } = {}) {
    const [quality, effort, exact] = settings(options);
    const chunks = [];
    let last = null;
    // The time of a frame is 3 bytes long and starts 20 bytes into its chunk.
    const time = (chunk) => chunk[20] | (chunk[21] << 8) | (chunk[22] << 16);
    return {
      /** Add a frame that is shown for `ms` milliseconds. */
      add(rgba, ms) {
        check(rgba, width, height, quality);
        ms = Math.max(0, Math.min(0xffffff, Math.round(ms)));
        const made = run(last ? [rgba, last] : [rgba], (at, room) => wasm.bwebp_frame(at, room, width, height, last ? 1 : 0, ms, quality, effort, exact));
        if (made.length) {
          chunks.push(made);
          last = rgba.slice();
          return;
        }
        // Nothing changed, so the frame before stays longer.
        const before = chunks[chunks.length - 1];
        const all = Math.min(0xffffff, time(before) + ms);
        before.set([all & 255, (all >> 8) & 255, all >> 16], 20);
      },
      /** Finish the file. */
      finish() {
        if (!chunks.length) throw new Error('bwebp: an animation needs a frame');
        const size = chunks.reduce((sum, c) => sum + c.length, 44);
        const file = new Uint8Array(size);
        const view = new DataView(file.buffer);
        const name = (at, text) => { for (let i = 0; i < 4; i++) file[at + i] = text.charCodeAt(i); };
        const three = (at, v) => { view.setUint16(at, v & 0xffff, true); file[at + 2] = v >> 16; };
        name(0, 'RIFF');
        view.setUint32(4, size - 8, true);
        name(8, 'WEBP');
        name(12, 'VP8X');
        view.setUint32(16, 10, true);
        view.setUint32(20, 0x12, true);
        three(24, width - 1);
        three(27, height - 1);
        name(30, 'ANIM');
        view.setUint32(34, 6, true);
        view.setUint16(42, loops, true);
        let at = 44;
        for (const c of chunks) { file.set(c, at); at += c.length; }
        return file;
      },
    };
  }

  return { encode, animate };
}
