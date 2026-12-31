/* 讀一個 16 kHz、單聲道、32 位元浮點的 WAV，交給 TinyASR 整段辨識，把文字印出來。只給測試用。 */
#include "tinyasr.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
  if (argc != 5) return 64;
  char err[512] = "";
  FILE *f = fopen(argv[4], "rb");
  if (f == NULL) return 66;
  fseek(f, 0, SEEK_END);
  long size = ftell(f);
  fseek(f, 0, SEEK_SET);
  unsigned char *all = malloc((size_t)size);
  if (all == NULL || fread(all, 1, (size_t)size, f) != (size_t)size || size < 44 || memcmp(all, "RIFF", 4) != 0) return 65;
  fclose(f);
  const float *pcm = NULL;
  size_t count = 0;
  for (long at = 12; at + 8 <= size;) {
    unsigned long len = all[at + 4] | all[at + 5] << 8 | all[at + 6] << 16 | (unsigned long)all[at + 7] << 24;
    if (memcmp(all + at, "data", 4) == 0) {
      if (len > (unsigned long)(size - at - 8)) len = (unsigned long)(size - at - 8);
      pcm = (const float *)(all + at + 8);
      count = len / 4;
      break;
    }
    at += 8 + (long)len + (long)(len & 1);
  }
  if (pcm == NULL || count < 1600) return 65;
  float *copy = malloc(count * sizeof(float));
  memcpy(copy, pcm, count * sizeof(float));
  tinyasr_models *m = tinyasr_load_file(argv[1], argv[2], err, sizeof err);
  if (m == NULL) { fprintf(stderr, "load: %s\n", err); return 1; }
  tinyasr_file *x = tinyasr_file_new(m, argv[3], 0, err, sizeof err);
  if (x == NULL) { fprintf(stderr, "language: %s\n", err); return 1; }
  tinyasr_file_push(x, copy, count);
  tinyasr_file_finish(x);
  const char *piece;
  while ((piece = tinyasr_file_next(x)) != NULL) printf("%s\n", piece);
  tinyasr_file_free(x);
  tinyasr_free(m);
  return 0;
}
