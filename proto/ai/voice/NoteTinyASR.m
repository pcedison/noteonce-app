#import "NoteTinyASR.h"
#if NOTE_TINYASR
#include "tinyasr.h"
#endif

@implementation NoteTinyASR

+ (BOOL)available {
#if NOTE_TINYASR
  return YES;
#else
  return NO;
#endif
}

+ (nullable NSString *)transcribe:(const float *)pcm
                            count:(NSInteger)count
                         language:(NSString *)language
                            model:(NSString *)model
                              vad:(NSString *)vad
                          threads:(NSInteger)threads
                            error:(NSError **)error {
  NSString *reason = @"missing";
#if NOTE_TINYASR
  char err[512] = "";
  tinyasr_models *m = tinyasr_load_file(model.fileSystemRepresentation, vad.fileSystemRepresentation, err, sizeof err);
  if (m != NULL) {
    if (threads > 1) tinyasr_set_threads(m, (uint32_t)threads);
    tinyasr_file *f = tinyasr_file_new(m, language.UTF8String, 0, err, sizeof err);
    if (f != NULL) {
      NSMutableArray<NSString *> *parts = [NSMutableArray array];
      tinyasr_file_push(f, pcm, (size_t)MAX(count, 0));
      tinyasr_file_finish(f);
      const char *piece;
      // 每次回來是一個 JSON 陣列，去掉外層的中括號後接起來。
      while ((piece = tinyasr_file_next(f)) != NULL) {
        NSString *s = [[NSString stringWithUTF8String:piece] stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
        if (s.length > 2 && [s hasPrefix:@"["] && [s hasSuffix:@"]"]) [parts addObject:[s substringWithRange:NSMakeRange(1, s.length - 2)]];
      }
      tinyasr_file_free(f);
      tinyasr_free(m);
      return [NSString stringWithFormat:@"[%@]", [parts componentsJoinedByString:@","]];
    }
    tinyasr_free(m);
  }
  reason = [NSString stringWithUTF8String:err] ?: @"failed";
#endif
  if (error != NULL) *error = [NSError errorWithDomain:@"NoteTinyASR" code:1 userInfo:@{NSLocalizedDescriptionKey: reason}];
  return nil;
}

@end
