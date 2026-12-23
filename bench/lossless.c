// Runs bwebp and libwebp over PNG files in one process and prints a line per picture:
// path, width, height, then nanoseconds and bytes for every setting. Each bwebp result is decoded
// with libwebp and compared with the picture; a difference stops the run.
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/decode.h>
#include <webp/encode.h>

uint32_t bwebp_encode(uint8_t *data, uint64_t len, uint32_t w, uint32_t h, uint32_t exact, uint32_t effort);

// Processor time of this thread: neither encoder uses more than one, and other programs don't count.
static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); }

static uint8_t *read_png(const char *path, uint32_t *w, uint32_t *h) {
  png_image im = {.version = PNG_IMAGE_VERSION};
  if (!png_image_begin_read_from_file(&im, path)) return NULL;
  im.format = PNG_FORMAT_RGBA;
  uint8_t *px = malloc(PNG_IMAGE_SIZE(im));
  if (!png_image_finish_read(&im, NULL, px, 0, NULL)) return free(px), NULL;
  *w = im.width, *h = im.height;
  return px;
}

static size_t libwebp(const uint8_t *px, int w, int h, int method, float quality, uint64_t *ns) {
  WebPConfig c;
  WebPPicture p;
  WebPMemoryWriter out;
  if (!WebPConfigInit(&c) || !WebPPictureInit(&p)) exit(1);
  c.lossless = 1, c.exact = 1, c.method = method, c.quality = quality;
  WebPMemoryWriterInit(&out);
  p.use_argb = 1, p.width = w, p.height = h, p.writer = WebPMemoryWrite, p.custom_ptr = &out;
  uint64_t t = now();
  if (!WebPPictureImportRGBA(&p, px, w * 4) || !WebPEncode(&c, &p)) exit(1);
  *ns = now() - t;
  size_t n = out.size;
  WebPPictureFree(&p), WebPMemoryWriterClear(&out);
  return n;
}

static size_t ours(const uint8_t *px, uint32_t w, uint32_t h, uint32_t effort, uint64_t *ns, const char *path) {
  size_t n = (size_t)w * h * 4, room = n + 65536;
  uint8_t *buf = malloc(room + 20);
  uint64_t t = now();
  memcpy(buf + 20, px, n);
  uint32_t size = bwebp_encode(buf + 20, room, w, h, 1, effort);
  *ns = now() - t;
  uint32_t pad = size + (size & 1), riff = pad + 12;
  memcpy(buf, "RIFF", 4), memcpy(buf + 4, &riff, 4), memcpy(buf + 8, "WEBPVP8L", 8), memcpy(buf + 16, &size, 4);
  buf[20 + size] = 0;
  int dw, dh;
  uint8_t *back = WebPDecodeRGBA(buf, pad + 20, &dw, &dh);
  if (!back || dw != (int)w || dh != (int)h || memcmp(back, px, n)) {
    fprintf(stderr, "WRONG at effort %u: %s\n", effort, path);
    exit(2);
  }
  WebPFree(back), free(buf);
  return pad + 20;
}

int main(int argc, char **argv) {
  // Method and quality pairs, from the fastest to the default to the slowest.
  static const int set[][2] = {{0, 0}, {2, 55}, {4, 75}, {6, 100}};
  int from = argc > 2 ? atoi(argv[1]) : 0, step = argc > 2 ? atoi(argv[2]) : 1;
  char path[4096];
  for (int i = 0; fgets(path, sizeof path, stdin); i++) {
    if (i % step != from) continue;
    path[strcspn(path, "\n")] = 0;
    uint32_t w, h;
    uint8_t *px = read_png(path, &w, &h);
    if (!px || w > 16383 || h > 16383) { fprintf(stderr, "skipped %s\n", path); continue; }
    printf("%s\t%u\t%u", path, w, h);
    int runs = (size_t)w * h < 10000 ? 5 : 1;
    for (int k = 0; k < 7; k++) {
      // The slowest setting takes seconds, so only every 20th picture gets it.
      if (k == 6 && i % 20) continue;
      uint64_t best = UINT64_MAX, ns;
      size_t size = 0;
      for (int r = 0; r < (k == 6 ? 1 : runs); r++) {
        size = k < 3 ? ours(px, w, h, k, &ns, path) : libwebp(px, w, h, set[k - 3][0], set[k - 3][1], &ns);
        if (ns < best) best = ns;
      }
      printf("\t%llu\t%zu", best, size);
    }
    printf("\n"), fflush(stdout);
    free(px);
  }
}
