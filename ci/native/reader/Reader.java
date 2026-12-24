package lab.reader;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Rect;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.File;
import java.io.FileOutputStream;
import org.json.JSONArray;

/** 只裝在拋棄式模擬器：和 TalkBack 一樣一直連著，收到廣播才把此刻讀得到的內容寫成檔案。不屬於 App。 */
public class Reader extends AccessibilityService {
  @Override protected void onServiceConnected() {
    registerReceiver(new BroadcastReceiver() {
      @Override public void onReceive(Context context, Intent intent) {
        if (intent.hasExtra("explore")) explore(intent.getBooleanExtra("explore", false));
        String id = intent.getStringExtra("id");
        if (id == null) return;
        try {
          JSONArray rows = new JSONArray();
          Rect screen = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds();
          walk(getRootInActiveWindow(), screen, rows, 0);
          File part = new File(getFilesDir(), id + ".part");
          try (FileOutputStream out = new FileOutputStream(part)) { out.write(rows.toString().getBytes("UTF-8")); }
          part.renameTo(new File(getFilesDir(), id + ".json"));
        } catch (Exception error) { android.util.Log.e("LABREADER", "dump", error); }
      }
    }, new IntentFilter("lab.reader.DUMP"), Context.RECEIVER_EXPORTED);
  }

  void explore(boolean on) {
    AccessibilityServiceInfo info = getServiceInfo();
    int flag = AccessibilityServiceInfo.FLAG_REQUEST_TOUCH_EXPLORATION_MODE;
    info.flags = on ? info.flags | flag : info.flags & ~flag;
    setServiceInfo(info);
  }

  static String text(CharSequence value) { return value == null ? "" : value.toString(); }

  void walk(AccessibilityNodeInfo node, Rect screen, JSONArray rows, int depth) {
    if (node == null || depth > 80) return;
    Rect box = new Rect();
    node.getBoundsInScreen(box);
    if (!box.intersect(screen)) box.setEmpty();
    rows.put(new JSONArray().put(text(node.getClassName())).put(text(node.getContentDescription())).put(text(node.getText()))
        .put(text(node.getHintText())).put(box.left).put(box.top).put(box.right).put(box.bottom).put(node.isVisibleToUser()).put(depth));
    for (int i = 0; i < node.getChildCount(); i++) walk(node.getChild(i), screen, rows, depth + 1);
  }

  @Override public void onAccessibilityEvent(AccessibilityEvent event) {}
  @Override public void onInterrupt() {}
}
