// Races dist/bwebp.wasm against libwebp's WebAssembly build with SIMD, from @jsquash/webp, in a browser.
//
//   npm install --no-save playwright esbuild @jsquash/webp
//   node bench/wasm.mjs PATHS.txt [webkit|chrome] [EVERY]
//
// PATHS.txt lists PNG files; every EVERYth is used. Pixels come from a canvas, so both get the same.
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { build } from 'esbuild';
import playwright from 'playwright';

const [list, engine = 'webkit', every = '20'] = process.argv.slice(2);
const paths = readFileSync(list, 'utf8').split('\n').filter(Boolean).filter((_, i) => i % +every === 0);

const page = `
import { load } from ${JSON.stringify(new URL('../dist/bwebp.js', import.meta.url).pathname)};
import factory from '@jsquash/webp/codec/enc/webp_enc_simd.js';
import wasmBinary from '@jsquash/webp/codec/enc/webp_enc_simd.wasm';
import { defaultOptions } from '@jsquash/webp/meta.js';
let ours, theirs;
window.init = async () => {
  ours = await load('/bwebp.wasm');
  theirs = await factory({ wasmBinary, noInitialRun: true });
};
window.race = async (i) => {
  const bitmap = await createImageBitmap(await (await fetch('/png/' + i)).blob());
  const { width: w, height: h } = bitmap;
  const g = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });
  g.drawImage(bitmap, 0, 0);
  const px = g.getImageData(0, 0, w, h).data;
  const lib = (o) => theirs.encode(px, w, h, { ...defaultOptions, ...o });
  const jobs = [
    () => ours.encode(px, w, h, { effort: 0 }), () => ours.encode(px, w, h, { effort: 1 }), () => ours.encode(px, w, h, { effort: 2 }),
    () => lib({ lossless: 1, exact: 1, method: 0, quality: 0 }), () => lib({ lossless: 1, exact: 1, method: 4, quality: 75 }),
    () => ours.encode(px, w, h, { quality: 75, effort: 1 }), () => lib({ method: 4, quality: 75 }),
  ];
  return jobs.map((job) => {
    let best = Infinity, size = 0;
    // The first run also pays for compiling, so the better of two counts.
    for (let k = 0; k < 2; k++) {
      const t = performance.now();
      // WebKit's clock only counts whole milliseconds, so short jobs are repeated.
      let n = 0, took = 0;
      do { size = job().length; n++; took = performance.now() - t; } while (took < 5);
      best = Math.min(best, took / n);
    }
    return [best, size];
  });
};`;
const made = await build({ stdin: { contents: page, resolveDir: new URL('.', import.meta.url).pathname }, bundle: true, write: false, format: 'iife', loader: { '.wasm': 'binary' }, define: { 'import.meta.url': 'location.href' } });
const server = createServer((q, r) => {
  if (q.url === '/') { r.setHeader('content-type', 'text/html'); r.end('<!doctype html><script src="/page.js"></script>'); }
  else if (q.url === '/page.js') r.end(made.outputFiles[0].contents);
  else if (q.url === '/bwebp.wasm') r.end(readFileSync(new URL('../dist/bwebp.wasm', import.meta.url)));
  else if (q.url.startsWith('/png/')) r.end(readFileSync(paths[+q.url.slice(5)]));
  else { r.statusCode = 404; r.end(); }
}).listen(0);
const browser = await (engine === 'chrome' ? playwright.chromium.launch({ channel: 'chrome' }) : playwright.webkit.launch());
try {
  const tab = await browser.newPage();
  await tab.goto(`http://localhost:${server.address().port}`);
  await tab.evaluate(() => init());
  const names = ['lossless: bwebp 0', 'bwebp 1', 'bwebp 2', 'libwebp m0 q0', 'libwebp m4 q75', 'lossy q75: bwebp 1', 'libwebp m4'];
  const sums = names.map(() => [0, 0]);
  let faster = 0, done = 0;
  for (let i = 0; i < paths.length; i++) {
    let r;
    try { r = await tab.evaluate((i) => race(i), i); } catch (e) { console.log('skipped', paths[i], String(e).slice(0, 120)); continue; }
    r.forEach(([t, s], k) => { sums[k][0] += t; sums[k][1] += s; });
    faster += r[1][0] < r[4][0];
    done++;
  }
  console.log(`${engine}, ${done} pictures`);
  names.forEach((n, k) => console.log(`${n.padEnd(20)} ${(sums[k][0] / 1000).toFixed(1).padStart(7)} s ${(sums[k][1] / 1e6).toFixed(2).padStart(8)} MB`));
  console.log(`lossless bwebp 1 is faster than libwebp m4 on ${faster}`);
} finally {
  await browser.close();
  server.close();
}
