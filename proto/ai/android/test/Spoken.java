import expo.modules.notemind.Voice;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

// 用和 Android 相同的那一段程式，把一個 16 kHz 浮點 WAV 交給 TinyASR。輸出要和 spoken.c 的一模一樣。
public final class Spoken {
  public static void main(String[] a) throws Exception {
    System.loadLibrary("notevoice");
    byte[] all = Files.readAllBytes(Paths.get(a[3]));
    ByteBuffer b = ByteBuffer.wrap(all).order(ByteOrder.LITTLE_ENDIAN);
    float[] pcm = null;
    for (int at = 12; at + 8 <= all.length; ) {
      int len = b.getInt(at + 4);
      if (all[at] == 'd' && all[at + 1] == 'a' && all[at + 2] == 't' && all[at + 3] == 'a') {
        len = Math.min(len, all.length - at - 8);
        pcm = new float[len / 4];
        for (int i = 0; i < pcm.length; i++) pcm[i] = b.getFloat(at + 8 + i * 4);
        break;
      }
      at += 8 + len + (len & 1);
    }
    byte[] out = Voice.transcribe(pcm, a[2], a[0], a[1], 0);
    String text = new String(out, 1, out.length - 1, StandardCharsets.UTF_8);
    if (out[0] != '1') { System.err.println(text); System.exit(1); }
    System.out.print(text);
    byte[] bad = Voice.transcribe(pcm, "xx", a[0], a[1], 0);
    if (bad[0] != '0' || bad.length < 2) { System.err.println("an unknown language must be refused"); System.exit(1); }
  }
}
