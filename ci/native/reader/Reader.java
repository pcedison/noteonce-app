package lab.reader;

import android.accessibilityservice.AccessibilityService;
import android.content.*;
import android.util.Log;
import android.view.accessibility.*;

/** 只在拋棄式模擬器使用：像 TalkBack 一樣一直連著，收到廣播才把目前讀得到的內容印到紀錄。 */
public class Reader extends AccessibilityService {
  static final String TAG = "LABREADER";
  int events;

  @Override protected void onServiceConnected() {
    registerReceiver(new BroadcastReceiver() {
      @Override public void onReceive(Context c, Intent i) {
        String id = i.getStringExtra("id");
        if (i.getBooleanExtra("fresh", false)) clearCache();
        AccessibilityNodeInfo root = getRootInActiveWindow();
        int n = walk(id, root, 0);
        Log.i(TAG, id + " END nodes=" + n + " events=" + events + " root=" + (root == null ? "null" : root.getPackageName()));
      }
    }, new IntentFilter("lab.reader.DUMP"), Context.RECEIVER_EXPORTED);
    Log.i(TAG, "CONNECTED");
  }

  int walk(String id, AccessibilityNodeInfo node, int depth) {
    if (node == null || depth > 60) return 0;
    int n = 1;
    CharSequence a = node.getContentDescription(), b = node.getText();
    if (a != null && a.length() > 0 || b != null && b.length() > 0)
      Log.i(TAG, id + " NODE " + (a != null && a.length() > 0 ? a : b).toString().replace('\n', ' '));
    for (int i = 0; i < node.getChildCount(); i++) n += walk(id, node.getChild(i), depth + 1);
    return n;
  }

  @Override public void onAccessibilityEvent(AccessibilityEvent e) { events++; }
  @Override public void onInterrupt() {}
}
