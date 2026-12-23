// Encodes animations with bwebp and with libwebp's WebPAnimEncoder in one process and prints
// nanoseconds of processor time and bytes for each. Reads lines of "NAME WIDTH HEIGHT FRAMES MS
// FILE.rgba", where the file holds the pixels of every frame. Every result is decoded with
// WebPAnimDecoder; lossless ones must match the source.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/demux.h>
#include <webp/encode.h>
#include <webp/mux.h>

uint32_t bwebp_frame(uint8_t *data, uint64_t len, uint32_t w, uint32_t h, uint32_t follows, uint32_t ms, uint32_t quality, uint32_t effort, uint32_t exact);

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); }
static void put(uint8_t *to, uint32_t v, int n) { while (n--) *to++ = v, v >>= 8; }

static size_t ours(const uint8_t *px, int w, int h, int count, int ms, int quality, int effort, uint8_t **out, uint64_t *ns) {
  size_t size = (size_t)w * h * 4, room = size * 2 + 65536, n = 44, last = 0;
  uint8_t *buf = malloc(room), *file = malloc(size * count + 1000000);
  uint64_t t = now();
  for (int i = 0; i < count; i++) {
    memcpy(buf, px + size * i, size);
    if (i) memcpy(buf + size, px + size * (i - 1), size);
    uint32_t made = bwebp_frame(buf, room, w, h, i > 0, ms, quality, effort, 1);
    if (!made) {
      put(file + last + 20, (file[last + 20] | file[last + 21] << 8 | file[last + 22] << 16) + ms, 3);
      continue;
    }
    memcpy(file + n, buf, made);
    last = n, n += made;
  }
  *ns = now() - t;
  memcpy(file, "RIFF", 4), put(file + 4, n - 8, 4), memcpy(file + 8, "WEBPVP8X", 8), put(file + 16, 10, 4);
  put(file + 20, 0x12, 4), put(file + 24, w - 1, 3), put(file + 27, h - 1, 3);
  memcpy(file + 30, "ANIM", 4), put(file + 34, 6, 4), put(file + 38, 0, 4), put(file + 42, 0, 2);
  free(buf);
  *out = file;
  return n;
}

static size_t theirs(const uint8_t *px, int w, int h, int count, int ms, int quality, int method, int small, uint8_t **out, uint64_t *ns) {
  WebPAnimEncoderOptions o;
  WebPConfig c;
  WebPData made;
  if (!WebPAnimEncoderOptionsInit(&o) || !WebPConfigInit(&c)) exit(1);
  o.minimize_size = small;
  c.lossless = quality > 100, c.exact = quality > 100, c.method = method, c.quality = quality > 100 ? 75 : quality;
  WebPDataInit(&made);
  uint64_t t = now();
  WebPAnimEncoder *e = WebPAnimEncoderNew(w, h, &o);
  for (int i = 0; i < count; i++) {
    WebPPicture p;
    if (!WebPPictureInit(&p)) exit(1);
    p.use_argb = 1, p.width = w, p.height = h;
    if (!WebPPictureImportRGBA(&p, px + (size_t)w * h * 4 * i, w * 4) || !WebPAnimEncoderAdd(e, &p, i * ms, &c)) exit(1);
    WebPPictureFree(&p);
  }
  if (!WebPAnimEncoderAdd(e, NULL, count * ms, NULL) || !WebPAnimEncoderAssemble(e, &made)) exit(1);
  *ns = now() - t;
  WebPAnimEncoderDelete(e);
  *out = (uint8_t *)made.bytes;
  return made.size;
}

// The mean squared error of all frames, or -1 if the file is broken.
static double check(const uint8_t *file, size_t n, const uint8_t *px, int w, int h, int count, int ms) {
  WebPData d = {file, n};
  WebPAnimDecoder *a = WebPAnimDecoderNew(&d, NULL);
  if (!a) return -1;
  uint8_t *got;
  int end, at = 0;
  double sum = 0;
  size_t size = (size_t)w * h * 4;
  while (WebPAnimDecoderHasMoreFrames(a)) {
    if (!WebPAnimDecoderGetNext(a, &got, &end)) return -1;
    for (; at < count && at * ms < end; at++)
      for (size_t i = 0; i < size; i++) {
        double e = (double)got[i] - px[size * at + i];
        if (px[size * at + (i | 3)]) sum += e * e;
      }
  }
  WebPAnimDecoderDelete(a);
  return at == count ? sum / ((double)size * count) : -1;
}

int main(void) {
  char name[256], path[3000];
  int w, h, count, ms;
  while (scanf("%255s %d %d %d %d %2999s", name, &w, &h, &count, &ms, path) == 6) {
    size_t n = (size_t)w * h * 4 * count;
    uint8_t *px = malloc(n), *out;
    FILE *f = fopen(path, "rb");
    if (!f || fread(px, 1, n, f) != n) return 1;
    fclose(f);
    printf("%s\t%d\t%d\t%d", name, w, h, count);
    for (int lossy = 0; lossy < 2; lossy++)
      for (int k = 0; k < 6; k++) {
        uint64_t ns;
        int q = lossy ? 75 : 101;
        size_t size = k < 3 ? ours(px, w, h, count, ms, q, k, &out, &ns) : theirs(px, w, h, count, ms, q, k == 3 ? 0 : 4, k == 5, &out, &ns);
        double e = check(out, size, px, w, h, count, ms);
        if (e < 0 || (!lossy && e > 0)) { fprintf(stderr, "WRONG: %s, encoder %d, lossy %d, error %f\n", name, k, lossy, e); if (k < 3) return 2; }
        printf("\t%llu\t%zu\t%.2f", ns, size, e);
        free(out);
      }
    printf("\n"), fflush(stdout);
    free(px);
  }
}
