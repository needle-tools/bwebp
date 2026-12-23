// Runs any number of lossless settings over PNG files, taking turns, in one process and one thread.
// Prints path, pixels, then the process's processor time in microseconds and bytes for every setting. Each file is
// decoded with libwebp and compared with the picture: a size ending in ! belongs to a wrong picture, one
// in ~ to a picture that lost colours under fully transparent pixels.
// Settings are LIBRARY:EFFORT, a library with a `bwebp_file` entry point, or libwebp:METHOD:QUALITY.
// Quick settings run five times and the best counts, those over 20 ms three times, over 200 ms once.
//   find DIR -name '*.png' | ./frontier ./libbwebp.dylib:1 libwebp:4:75
#include <dlfcn.h>
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/decode.h>
#include <webp/encode.h>

typedef uint32_t (*encoder)(uint8_t *, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef struct { encoder run; int level; float quality; } setting;

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_PROCESS_CPUTIME_ID); }

static size_t libwebp(uint8_t *data, int w, int h, setting s, size_t room, uint64_t *ns) {
  WebPConfig c;
  WebPPicture p;
  WebPMemoryWriter out;
  uint64_t from = now();
  WebPConfigInit(&c);
  c.lossless = 1, c.exact = 1, c.method = s.level, c.quality = s.quality;
  WebPPictureInit(&p);
  WebPMemoryWriterInit(&out);
  p.use_argb = 1, p.width = w, p.height = h, p.writer = WebPMemoryWrite, p.custom_ptr = &out;
  int ok = WebPPictureImportRGBA(&p, data, w * 4) && WebPEncode(&c, &p);
  *ns = now() - from;
  size_t size = ok && out.size <= room ? out.size : 0;
  memcpy(data, out.mem, size);
  WebPPictureFree(&p);
  WebPMemoryWriterClear(&out);
  return size;
}

int main(int count, char **args) {
  setting all[64];
  int n = count - 1;
  if (n < 1 || n > 64) return 2;
  for (int i = 0; i < n; i++) {
    char *a = args[i + 1], *colon = strchr(a, ':');
    if (!colon) return 2;
    *colon = 0;
    all[i] = (setting){NULL, atoi(colon + 1), 0};
    if (!strcmp(a, "libwebp")) { char *q = strchr(colon + 1, ':'); all[i].quality = q ? atof(q + 1) : 75; continue; }
    void *library = dlopen(a, RTLD_NOW | RTLD_LOCAL);
    if (!library || !(all[i].run = (encoder)dlsym(library, "bwebp_file"))) return fprintf(stderr, "%s: no bwebp_file\n", a), 2;
  }
  char path[4096];
  while (fgets(path, sizeof path, stdin)) {
    path[strcspn(path, "\n")] = 0;
    png_image im = {.version = PNG_IMAGE_VERSION};
    if (!png_image_begin_read_from_file(&im, path)) continue;
    im.format = PNG_FORMAT_RGBA;
    size_t size = PNG_IMAGE_SIZE(im), room = size + 65536;
    uint8_t *px = malloc(size), *data = malloc(room);
    if (!png_image_finish_read(&im, NULL, px, 0, NULL)) { free(px), free(data); continue; }
    uint64_t best[64];
    size_t bytes[64];
    char bad[64];
    memset(best, 255, sizeof best);
    for (int round = 0; round < 5; round++)
      for (int i = 0; i < n; i++) {
        if ((round >= 1 && best[i] > 200000000) || (round >= 3 && best[i] > 20000000)) continue;
        uint64_t took;
        memcpy(data, px, size);
        if (all[i].run) {
          uint64_t from = now();
          bytes[i] = all[i].run(data, room, im.width, im.height, 101, all[i].level, 1);
          took = now() - from;
        } else bytes[i] = libwebp(data, im.width, im.height, all[i], room, &took);
        if (took < best[i]) best[i] = took;
        if (round) continue;
        int w, h;
        uint8_t *back = WebPDecodeRGBA(data, bytes[i], &w, &h);
        // 1: only colours under fully transparent pixels differ, 2: the picture does.
        bad[i] = !back || w != (int)im.width || h != (int)im.height ? 2 : 0;
        for (size_t k = 0; bad[i] < 2 && k < size; k += 4)
          if (memcmp(back + k, px + k, 4)) bad[i] = back[k + 3] || px[k + 3] ? 2 : 1;
        WebPFree(back);
      }
    printf("%s\t%llu", path, (unsigned long long)im.width * im.height);
    for (int i = 0; i < n; i++) printf("\t%.1f\t%zu%s", best[i] / 1e3, bytes[i], bad[i] == 2 ? "!" : bad[i] ? "~" : "");
    puts("");
    fflush(stdout);
    free(px), free(data);
  }
}
