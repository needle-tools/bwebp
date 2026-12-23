// Encode through dist/bwebp.js and check the files with webpinfo and Python's Pillow.
// usage: node test/js.mjs
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import { load } from '../dist/bwebp.js';

const bwebp = await load(readFileSync(new URL('../dist/bwebp.wasm', import.meta.url)));
const folder = mkdtempSync(join(tmpdir(), 'bwebp-'));
const [w, h] = [201, 99];
const paint = (step) => {
  const a = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const inside = Math.abs(x - 40 - step * 20) < 12 && Math.abs(y - 50) < 12;
    a.set(inside ? [220, 30, 30, 255] : [x, y * 2, 120, 255], (y * w + x) * 4);
  }
  return a;
};
const read = (file) => JSON.parse(execFileSync('python3', ['-c', `
import sys, json, hashlib
from PIL import Image
im = Image.open(sys.argv[1]); out = []
for i in range(getattr(im, 'n_frames', 1)):
    im.seek(i); sum = hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest(); out.append([im.info.get('duration', 0), sum])
print(json.dumps(out))`, file]));
const hash = async (a) => Buffer.from(await crypto.subtle.digest('SHA-256', a)).toString('hex');
try {
  for (const quality of [undefined, 80]) {
    const still = join(folder, 'still.webp');
    writeFileSync(still, bwebp.encode(paint(0), w, h, { quality }));
    execFileSync('webpinfo', ['-quiet', still]);
    const film = bwebp.animate(w, h, { quality });
    for (const step of [0, 1, 1, 2, 3]) film.add(paint(step), 50);
    const moving = join(folder, 'moving.webp');
    writeFileSync(moving, film.finish());
    execFileSync('webpinfo', ['-quiet', moving]);
    const frames = read(moving);
    assert.deepEqual(frames.map((f) => f[0]), [50, 100, 50, 50]);
    if (quality === undefined) {
      assert.equal(read(still)[0][1], await hash(paint(0)));
      for (let i = 0; i < 4; i++) assert.equal(frames[i][1], await hash(paint(i)));
    }
  }
  assert.throws(() => bwebp.encode(new Uint8Array(4), 2, 2), RangeError);
  console.log('ok');
} finally {
  rmSync(folder, { recursive: true });
}
