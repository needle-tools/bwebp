// Encodes PNG files, blended onto white, with bwebp and libwebp at several qualities in one process.
// Writes the files to a folder and prints a line for each: picture, encoder, quality, nanoseconds of
// processor time, bytes. usage: lossy FROM STEP FOLDER < PATHS
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <webp/encode.h>

uint32_t bwebp_file(uint8_t *data, uint64_t len, uint32_t w, uint32_t h, uint32_t quality, uint32_t effort, uint32_t exact);

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); }

static void save(const char *folder, int i, const char *who, int q, const uint8_t *data, size_t n, uint64_t ns) {
  char to[4096];
  snprintf(to, sizeof to, "%s/%d.%s.%d.webp", folder, i, who, q);
  FILE *f = fopen(to, "wb");
  if (!f || fwrite(data, 1, n, f) != n) exit(1);
  fclose(f);
  printf("%d\t%s\t%d\t%llu\t%zu\n", i, who, q, ns, n);
}

int main(int argc, char **argv) {
  static const int ours[] = {30, 50, 75, 90}, theirs[] = {15, 35, 55, 75, 87, 96}, methods[] = {0, 4, 6};
  if (argc < 4) return 1;
  int from = atoi(argv[1]), step = atoi(argv[2]);
  char path[4096], name[32];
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
    for (int e = 0; e < 3; e++)
      for (int k = 0; k < 4; k++) {
        uint64_t t = now();
        for (size_t p = 0; p < n; p++) memcpy(rgba + p * 4, rgb + p * 3, 3), rgba[p * 4 + 3] = 255;
        uint32_t size = bwebp_file(rgba, n * 4 + 65536, im.width, im.height, ours[k], e, 1);
        t = now() - t;
        snprintf(name, sizeof name, "bwebp%d", e);
        save(argv[3], i, name, ours[k], rgba, size, t);
      }
    for (int m = 0; m < 3; m++)
      for (int k = 0; k < 6; k++) {
        WebPConfig c;
        WebPPicture p;
        WebPMemoryWriter out;
        if (!WebPConfigInit(&c) || !WebPPictureInit(&p)) return 1;
        c.method = methods[m], c.quality = theirs[k];
        WebPMemoryWriterInit(&out);
        p.width = im.width, p.height = im.height, p.writer = WebPMemoryWrite, p.custom_ptr = &out;
        uint64_t t = now();
        if (!WebPPictureImportRGB(&p, rgb, im.width * 3) || !WebPEncode(&c, &p)) return 1;
        t = now() - t;
        snprintf(name, sizeof name, "libwebp%d", methods[m]);
        save(argv[3], i, name, theirs[k], out.mem, out.size, t);
        WebPPictureFree(&p), WebPMemoryWriterClear(&out);
      }
    fflush(stdout);
    free(rgb), free(rgba);
  }
}
