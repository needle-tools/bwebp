// Encodes PNG files, blended onto white, at several qualities with any number of encoders, taking turns,
// in one process. Writes the files to a folder and prints a line for each: picture, setting, quality,
// nanoseconds of the process's processor time, bytes.
// Settings are LIBRARY:EFFORT, for bwebp or one made by others/build.sh, or libwebp:METHOD.
//   ./lossy FROM STEP FOLDER ./libbwebp.dylib:1 ./rs.dylib:204 libwebp:4 < PATHS
#include <dlfcn.h>
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/encode.h>

typedef uint32_t (*encoder)(uint8_t *, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

static const int qualities[] = {30, 55, 75, 92};

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_PROCESS_CPUTIME_ID); }

int main(int argc, char **argv) {
  if (argc < 5 || argc > 60) return 1;
  int from = atoi(argv[1]), step = atoi(argv[2]), level[64];
  encoder run[64] = {0};
  char path[4096], name[4096];
  for (int s = 4; s < argc; s++) {
    char *colon = strrchr(argv[s], ':');
    if (!colon) return 1;
    *colon = 0, level[s] = atoi(colon + 1);
    if (strcmp(argv[s], "libwebp")) {
      void *library = dlopen(argv[s], RTLD_NOW | RTLD_LOCAL);
      if (!library || !(run[s] = (encoder)dlsym(library, "bwebp_file"))) return fprintf(stderr, "%s: no bwebp_file\n", argv[s]), 1;
    }
    *colon = ':';
  }
  for (int i = 0; fgets(path, sizeof path, stdin); i++) {
    if (i % step != from) continue;
    path[strcspn(path, "\n")] = 0;
    png_image im = {.version = PNG_IMAGE_VERSION};
    if (!png_image_begin_read_from_file(&im, path)) return 1;
    im.format = PNG_FORMAT_RGB;
    size_t n = (size_t)im.width * im.height;
    uint8_t *rgb = malloc(n * 3), *rgba = malloc(n * 4 + 65536);
    png_color white = {255, 255, 255};
    if (!png_image_finish_read(&im, &white, rgb, 0, NULL)) return 1;
    snprintf(name, sizeof name, "%s/%d.png", argv[3], i);
    if (!png_image_write_to_file(&im, name, 0, rgb, 0, NULL)) return 1;
    for (int k = 0; k < 4; k++)
      for (int s = 4; s < argc; s++) {
        WebPPicture p;
        WebPMemoryWriter out;
        WebPMemoryWriterInit(&out);
        for (size_t at = 0; at < n; at++) memcpy(rgba + at * 4, rgb + at * 3, 3), rgba[at * 4 + 3] = 255;
        uint8_t *made = rgba;
        size_t size;
        uint64_t t = now();
        if (run[s]) size = run[s](rgba, n * 4 + 65536, im.width, im.height, qualities[k], level[s], 1);
        else {
          WebPConfig c;
          if (!WebPConfigInit(&c) || !WebPPictureInit(&p)) return 1;
          c.method = level[s], c.quality = qualities[k];
          p.width = im.width, p.height = im.height, p.writer = WebPMemoryWrite, p.custom_ptr = &out;
          if (!WebPPictureImportRGBX(&p, rgba, im.width * 4) || !WebPEncode(&c, &p)) return 1;
          WebPPictureFree(&p), made = out.mem, size = out.size;
        }
        t = now() - t;
        if (!size) { fprintf(stderr, "%s failed on %s at %d\n", argv[s], path, qualities[k]); continue; }
        snprintf(name, sizeof name, "%s/%d.%d.%d.webp", argv[3], i, s - 4, qualities[k]);
        FILE *f = fopen(name, "wb");
        if (!f || fwrite(made, 1, size, f) != size) return 1;
        fclose(f);
        printf("%d\t%d\t%d\t%llu\t%zu\n", i, s - 4, qualities[k], t, size);
        WebPMemoryWriterClear(&out);
      }
    fflush(stdout);
    free(rgb), free(rgba);
  }
}
