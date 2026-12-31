/* TinyASR 接到 Android 的那一小段。整段錄音一次辨識。
   回傳位元組：第一個是 '1'（成功）或 '0'（失敗），後面是 UTF-8 文字。成功時每一行是一個 JSON 陣列。 */
#include <jni.h>
#include <stdlib.h>
#include <string.h>
#include "tinyasr.h"

static jbyteArray reply(JNIEnv *env, char mark, const char *text, size_t length) {
  jbyteArray out = (*env)->NewByteArray(env, (jsize)(length + 1));
  if (out == NULL) return NULL;
  (*env)->SetByteArrayRegion(env, out, 0, 1, (const jbyte *)&mark);
  if (length > 0) (*env)->SetByteArrayRegion(env, out, 1, (jsize)length, (const jbyte *)text);
  return out;
}

JNIEXPORT jbyteArray JNICALL Java_expo_modules_notemind_Voice_transcribe(JNIEnv *env, jclass type, jfloatArray pcm, jstring language,
                                                                          jstring model, jstring vad, jint threads) {
  (void)type;
  char err[512] = "";
  char *text = NULL;
  size_t used = 0, room = 0;
  int ok = 0;
  const char *model_path = (*env)->GetStringUTFChars(env, model, NULL);
  const char *vad_path = (*env)->GetStringUTFChars(env, vad, NULL);
  const char *lang = (*env)->GetStringUTFChars(env, language, NULL);
  if (model_path != NULL && vad_path != NULL && lang != NULL) {
    tinyasr_models *m = tinyasr_load_file(model_path, vad_path, err, sizeof err);
    if (m != NULL) {
      if (threads > 1) tinyasr_set_threads(m, (uint32_t)threads);
      tinyasr_file *f = tinyasr_file_new(m, lang, 0, err, sizeof err);
      if (f != NULL) {
        jsize count = (*env)->GetArrayLength(env, pcm);
        jfloat *samples = (*env)->GetFloatArrayElements(env, pcm, NULL);
        if (samples != NULL) {
          tinyasr_file_push(f, samples, (size_t)count);
          (*env)->ReleaseFloatArrayElements(env, pcm, samples, JNI_ABORT);
          tinyasr_file_finish(f);
          const char *piece;
          ok = 1;
          while ((piece = tinyasr_file_next(f)) != NULL) {
            size_t n = strlen(piece);
            if (used + n + 1 > room) {
              size_t want = (used + n + 1) * 2;
              char *grown = realloc(text, want);
              if (grown == NULL) { ok = 0; strcpy(err, "memory"); break; }
              text = grown;
              room = want;
            }
            memcpy(text + used, piece, n);
            used += n;
            text[used++] = '\n';
          }
        } else strcpy(err, "memory");
        tinyasr_file_free(f);
      }
      tinyasr_free(m);
    }
  } else strcpy(err, "memory");
  if (lang != NULL) (*env)->ReleaseStringUTFChars(env, language, lang);
  if (vad_path != NULL) (*env)->ReleaseStringUTFChars(env, vad, vad_path);
  if (model_path != NULL) (*env)->ReleaseStringUTFChars(env, model, model_path);
  jbyteArray out = ok ? reply(env, '1', text, used) : reply(env, '0', err, strlen(err));
  free(text);
  return out;
}
