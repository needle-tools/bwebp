// Races encoders that write animations, taking turns, in one process. Prints name, width, height and
// frames, then the process's processor time in microseconds and bytes for every setting; a size ending
// in ! belongs to an animation that can't be read or, if lossless, is wrong. Reads the same list as
// animation.c. The quality is 0 to 100, or 101 for lossless. Files are kept in FOLDER unless it is -.
// Settings are bwebp:EFFORT, libwebp:METHOD, or LIBRARY:EFFORT for one made by others/build.sh.
//   ./films 101 - bwebp:1 libwebp:4 ./rs.dylib:204 < DIR/films/list.txt
#define main still_main
#include "animation.c"
#undef main
#include <dlfcn.h>

typedef uint32_t (*filmer)(uint8_t *, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

static uint64_t spent(void) { return clock_gettime_nsec_np(CLOCK_PROCESS_CPUTIME_ID); }

int main(int n, char **args) {
  char name[256], path[3000];
  int w, h, count, ms, level[32];
  filmer run[32] = {0};
  if (n < 4) return 2;
  int quality = atoi(args[1]);
  for (int i = 3; i < n && i < 32; i++) {
    char *colon = strrchr(args[i], ':');
    if (!colon) return 2;
    *colon = 0, level[i] = atoi(colon + 1);
    if (!strcmp(args[i], "bwebp") || !strcmp(args[i], "libwebp")) continue;
    void *library = dlopen(args[i], RTLD_NOW | RTLD_LOCAL);
    if (!library || !(run[i] = (filmer)dlsym(library, "bwebp_film"))) return fprintf(stderr, "%s: no bwebp_film\n", args[i]), 2;
  }
  while (scanf("%255s %d %d %d %d %2999s", name, &w, &h, &count, &ms, path) == 6) {
    size_t size = (size_t)w * h * 4 * count;
    uint8_t *px = malloc(size), *out;
    FILE *f = fopen(path, "rb");
    if (!f || fread(px, 1, size, f) != size) return 1;
    fclose(f);
    printf("%s\t%d\t%d\t%d", name, w, h, count);
    for (int i = 3; i < n && i < 32; i++) {
      uint64_t ns, from;
      size_t made;
      if (run[i]) {
        out = malloc(size + 65536);
        memcpy(out, px, size);
        from = spent();
        made = run[i](out, size + 65536, w, h, count, ms, quality, level[i]);
      } else {
        from = spent();
        made = !strcmp(args[i], "bwebp") ? ours(px, w, h, count, ms, quality, level[i], &out, &ns) : theirs(px, w, h, count, ms, quality, level[i], 0, &out, &ns);
      }
      uint64_t took = spent() - from;
      printf("\t%.1f\t%zu%s", took / 1e3, made, made && (quality > 100 ? check(out, made, px, w, h, count, ms) == 0 : check(out, made, px, w, h, count, ms) >= 0) ? "" : "!");
      if (strcmp(args[2], "-")) {
        snprintf(path, sizeof path, "%s/%s.%d.%d.webp", args[2], name, i - 3, quality);
        FILE *kept = fopen(path, "wb");
        if (!kept || fwrite(out, 1, made, kept) != made) return 1;
        fclose(kept);
      }
      free(out);
    }
    puts(""), fflush(stdout);
    free(px);
  }
}
