package expo.modules.notemind;

// 只給電腦上的測試用：名稱和 App 裡的一樣，才能載入同一份接到 TinyASR 的程式。
public final class Voice {
  public static native byte[] transcribe(float[] pcm, String language, String model, String vad, int threads);
}
