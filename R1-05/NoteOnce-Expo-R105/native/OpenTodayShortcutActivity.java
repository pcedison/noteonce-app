package invalid.noteonce.lab.r110;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

/** Keep a static shortcut's mandatory CLEAR_TASK away from the main task. */
public final class OpenTodayShortcutActivity extends Activity {
  @Override
  protected void onCreate(Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    // Construct a fixed explicit route; never copy the external intent or extras.
    Intent today = new Intent(this, MainActivity.class)
        .setAction(Intent.ACTION_VIEW)
        .setData(Uri.parse("noteonce-r110://today"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP
            | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    startActivity(today);
    finish();
  }
}
