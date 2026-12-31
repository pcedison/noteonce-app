// TinyASR（C 介面）包成一個類別，讓 Swift 那一側不用碰指標以外的東西。
// 沒有放進 TinyASR 的建置（例如只跑畫面測試）時，available 是 NO，其餘都回錯誤。
#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface NoteTinyASR : NSObject
+ (BOOL)available;
/// 整段錄音一次辨識。pcm 是 16 kHz、單聲道、-1 到 1 的浮點數。回傳 JSON 陣列，每一項是 {"text","start","end"}。
+ (nullable NSString *)transcribe:(const float *)pcm
                            count:(NSInteger)count
                         language:(NSString *)language
                            model:(NSString *)model
                              vad:(NSString *)vad
                          threads:(NSInteger)threads
                            error:(NSError **)error;
@end

NS_ASSUME_NONNULL_END
