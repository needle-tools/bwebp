// What adversarial.py needs of both codecs: timed encoding and decoding, stills and animations, in one
// process. bwebp is loaded from a library made from bwebp.main, which has every entry point.
#include <dlfcn.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/decode.h>
#include <webp/demux.h>
#include <webp/encode.h>
#include <webp/mux.h>

static uint32_t (*file_)(uint8_t *, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
static uint32_t (*frame_)(uint8_t *, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
static uint32_t (*decode_)(uint8_t *, uint64_t, uint32_t), (*wide_)(uint8_t *, uint64_t, uint32_t);

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); }

int adv_open(const char *path) {
  void *lib = dlopen(path, RTLD_NOW);
  if (!lib) return 0;
  file_ = dlsym(lib, "bwebp_file"), frame_ = dlsym(lib, "bwebp_frame");
  decode_ = dlsym(lib, "bwebp_decode"), wide_ = dlsym(lib, "bwebp_decode_wide");
  return file_ && frame_;
}
int adv_can_decode(void) { return decode_ != 0; }
void adv_free(void *p) { free(p); }

// A quality of 101 is lossless.
size_t adv_ours(const uint8_t *rgba, int w, int h, int q, int effort, int exact, uint8_t **out, uint64_t *ns) {
  size_t z = (size_t)w * h * 4;
  uint8_t *b = malloc(z + 65536 + z / 2);
  memcpy(b, rgba, z);
  uint64_t t = now();
  size_t n = file_(b, z + 65536 + z / 2, w, h, q, effort, exact);
  *ns = now() - t, *out = b;
  return n;
}

size_t adv_theirs(const uint8_t *rgba, int w, int h, int q, int lossless, int method, int exact, uint8_t **out, uint64_t *ns) {
  WebPConfig c;
  WebPPicture p;
  WebPMemoryWriter m;
  uint64_t t = now();
  WebPConfigInit(&c), WebPPictureInit(&p), WebPMemoryWriterInit(&m);
  c.lossless = lossless, c.method = method, c.quality = q, c.exact = exact;
  p.use_argb = lossless, p.width = w, p.height = h, p.writer = WebPMemoryWrite, p.custom_ptr = &m;
  int ok = WebPPictureImportRGBA(&p, rgba, w * 4) && WebPEncode(&c, &p);
  WebPPictureFree(&p);
  *ns = now() - t, *out = m.mem;
  return ok ? m.size : 0;
}

// Pixels of a still or 0 if it is refused.
size_t adv_read(const uint8_t *d, size_t n, uint8_t **out, uint64_t *ns) {
  int w, h;
  uint64_t t = now();
  *out = WebPDecodeRGBA(d, n, &w, &h);
  *ns = now() - t;
  return *out ? (size_t)w * h * 4 : 0;
}

// Every frame of an animation; `times` gets when each ends.
size_t adv_read_film(const uint8_t *d, size_t n, uint8_t **out, int *times, int most, int *frames) {
  WebPData data = {d, n};
  WebPAnimDecoderOptions o;
  WebPAnimInfo i;
  WebPAnimDecoderOptionsInit(&o), o.color_mode = MODE_RGBA;
  *out = 0, *frames = 0;
  WebPAnimDecoder *a = WebPAnimDecoderNew(&data, &o);
  if (!a) return 0;
  WebPAnimDecoderGetInfo(a, &i);
  size_t z = (size_t)i.canvas_width * i.canvas_height * 4;
  if (z * i.frame_count > (size_t)2 << 30) { WebPAnimDecoderDelete(a); return 1; }
  *out = malloc(z * i.frame_count + 1);
  int k = 0, at;
  uint8_t *px;
  while (WebPAnimDecoderHasMoreFrames(a) && WebPAnimDecoderGetNext(a, &px, &at)) {
    memcpy(*out + z * k, px, z);
    if (k < most) times[k] = at;
    k++;
  }
  *frames = k;
  int all = k == (int)i.frame_count;
  WebPAnimDecoderDelete(a);
  return all ? z * k : 0;
}

// `room` is how many bytes the pixels may take.
size_t adv_read_ours(const uint8_t *d, size_t n, size_t room, int wide, uint8_t **out, uint64_t *ns) {
  if (room < n + 65536) room = n + 65536;
  uint8_t *b = malloc(room);
  memcpy(b, d, n);
  uint64_t t = now();
  size_t z = (wide ? wide_ : decode_)(b, room, n);
  *ns = now() - t, *out = b;
  return z;
}

static void put(uint8_t *p, uint32_t v, int n) { while (n--) *p++ = v, v >>= 8; }

size_t adv_ours_film(const uint8_t *px, int w, int h, int frames, int ms, int q, int effort, int exact, uint8_t **out, uint64_t *ns) {
  size_t z = (size_t)w * h * 4, at = 44, room = 1 << 16;
  uint8_t *b = malloc(z * 2 + 65536), *made = malloc(room);
  size_t last = 0;
  uint64_t t = now();
  for (int i = 0; i < frames; i++) {
    memcpy(b, px + z * i, z);
    if (i) memcpy(b + z, px + z * (i - 1), z);
    size_t n = frame_(b, z * 2 + 65536, w, h, i > 0, ms, q, effort, exact);
    if (!n && i) {
      uint32_t all = made[last + 20] | made[last + 21] << 8 | made[last + 22] << 16;
      put(made + last + 20, all + ms, 3);
      continue;
    }
    if (at + n > room) made = realloc(made, room = (at + n) * 2);
    memcpy(made + at, b, n), last = at, at += n;
  }
  *ns = now() - t;
  memcpy(made, "RIFF\0\0\0\0WEBPVP8X\12\0\0\0\22\0\0\0\0\0\0\0\0\0ANIM\6\0\0\0\0\0\0\0\0\0", 44);
  put(made + 4, at - 8, 4), put(made + 24, w - 1, 3), put(made + 27, h - 1, 3);
  free(b);
  *out = made;
  return at;
}

size_t adv_theirs_film(const uint8_t *px, int w, int h, int frames, int ms, int q, int lossless, int method, int exact, uint8_t **out, uint64_t *ns) {
  size_t z = (size_t)w * h * 4;
  WebPAnimEncoderOptions o;
  WebPConfig c;
  WebPData d;
  uint64_t t = now();
  WebPAnimEncoderOptionsInit(&o), WebPConfigInit(&c), WebPDataInit(&d);
  c.lossless = lossless, c.exact = exact, c.method = method, c.quality = q;
  WebPAnimEncoder *a = WebPAnimEncoderNew(w, h, &o);
  for (int i = 0; i < frames; i++) {
    WebPPicture p;
    WebPPictureInit(&p);
    p.use_argb = 1, p.width = w, p.height = h;
    WebPPictureImportRGBA(&p, px + z * i, w * 4);
    WebPAnimEncoderAdd(a, &p, i * ms, &c);
    WebPPictureFree(&p);
  }
  WebPAnimEncoderAdd(a, 0, frames * ms, 0);
  WebPAnimEncoderAssemble(a, &d);
  WebPAnimEncoderDelete(a);
  *ns = now() - t, *out = (uint8_t *)d.bytes;
  return d.size;
}
