#!/usr/bin/env python3
"""Re-encode the pictures of libwebp's test files and check every result with several decoders.

The files (https://chromium.googlesource.com/webm/libwebp-test-data) test decoders. There is no
official suite for encoders, so this decodes each file with dwebp, encodes the pixels at every
effort and expects the same pixels back from dwebp, FFmpeg and any other decoder given.

usage: test/conformance.py PATH_TO_BWEBP DIR [DECODER...]

A DECODER reads file names from stdin and prints the SHA-256 of each picture's RGBA bytes.
"""
import glob, hashlib, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

exe, folder, extra = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]


def pixels(path):
    d = subprocess.run(['dwebp', '-quiet', path, '-pam', '-o', '-'], capture_output=True)
    m = re.match(rb'P7\nWIDTH (\d+)\nHEIGHT (\d+)\nDEPTH 4\n.*?ENDHDR\n', d.stdout, re.S)
    return (int(m[1]), int(m[2]), d.stdout[m.end():]) if d.returncode == 0 and m else None


def visible(raw):
    return b''.join(raw[i:i + 4] if raw[i + 3] else b'\0\0\0\0' for i in range(0, len(raw), 4))


def check(path, out):
    name = os.path.basename(path)[:-5]
    got = pixels(path)
    if not got:
        return name, [], ['no picture'], 0, 0
    w, h, raw = got
    source = os.path.join(out, name + '.rgba')
    with open(source, 'wb') as f:
        f.write(raw)
    made, bad, small = [], [], 0
    for effort in (0, 1, 2):
        for blend in (False, True):
            to = os.path.join(out, f'{name}.{effort}{"b" if blend else ""}.webp')
            e = subprocess.run([exe, *(['--blend'] if blend else []), f'--effort={effort}', str(w), str(h), source, to], capture_output=True)
            back = pixels(to) if e.returncode == 0 and os.path.exists(to) else None
            if not back:
                bad.append(f'{to}: not encoded or not decodable {e.stderr[:100]}')
                continue
            if (visible(back[2]) != visible(raw)) if blend else (back[2] != raw):
                bad.append(f'{to}: dwebp sees other pixels')
            info = subprocess.run(['webpinfo', '-quiet', to], capture_output=True, text=True)
            if info.returncode or 'No error detected' not in info.stdout + info.stderr and (info.stdout + info.stderr).strip():
                bad.append(f'{to}: webpinfo: {(info.stdout + info.stderr).strip()[:100]}')
            f = subprocess.run(['ffmpeg', '-v', 'error', '-i', to, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True)
            if f.stdout != back[2]:
                bad.append(f'{to}: ffmpeg sees other pixels {f.stderr[:100]}')
            made.append((to, hashlib.sha256(back[2]).hexdigest()))
            if effort == 2 and not blend:
                small = os.path.getsize(to)
    lib = os.path.join(out, name + '.lib.webp')
    with open(source, 'rb') as f:
        pam = b'P7\nWIDTH %d\nHEIGHT %d\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n' % (w, h) + f.read()
    subprocess.run(['cwebp', '-quiet', '-lossless', '-exact', '-m', '2', '-q', '55', '-o', lib, '--', '-'], input=pam)
    return name, made, bad, small, os.path.getsize(lib)


files = sorted(glob.glob(os.path.join(folder, '*.webp')))
with tempfile.TemporaryDirectory() as out, ThreadPoolExecutor(6) as pool:
    results = list(pool.map(lambda p: check(p, out), files))
    made = [m for r in results for m in r[1]]
    bad = [b for r in results for b in r[2] if b != 'no picture']
    for decoder in extra:
        d = subprocess.run([decoder], input='\n'.join(p for p, _ in made) + '\n', capture_output=True, text=True).stdout.split('\n')
        wrong = [(p, g) for (p, want), g in zip(made, d) if want != g]
        bad += [f'{p}: {decoder}: {g[:80]}' for p, g in wrong]
        print(f'{os.path.basename(decoder)}: {len(made) - len(wrong)} of {len(made)} match')
    skipped = [r[0] for r in results if r[2] == ['no picture']]
    worse = sorted(((r[3] / r[4], r[0], r[3], r[4]) for r in results if r[4]), reverse=True)
print('\n'.join(bad[:30]))
print(f'{len(files)} files, {len(skipped)} without a picture: {" ".join(skipped)}')
print(f'{len(made)} encodings, {len(bad)} problems')
print(f'effort 2: {sum(r[3] for r in results)} bytes, cwebp -m 2 -q 55: {sum(r[4] for r in results)} bytes')
print('largest against cwebp:', ', '.join(f'{n} {r * 100:.0f}% ({a} / {b})' for r, n, a, b in worse[:12]))
sys.exit(bool(bad))
