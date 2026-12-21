#!/usr/bin/env python3
"""Execute the real shortcut overlay against a small Android task/API test double.

The task model applies the static launcher's documented NEW_TASK|CLEAR_TASK flags
(0x1000c000 was observed on API35). This is a host regression, not an Android
framework/Launcher acceptance substitute. Native cold/warm taps remain required.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

APP = Path(__file__).resolve().parents[1]
ANDROID = '{http://schemas.android.com/apk/res/android}'
PACKAGE = 'invalid.noteonce.lab.r110'

STUBS = {
    'android/os/Bundle.java': 'package android.os; public class Bundle {}',
    'android/content/Context.java': 'package android.content; public class Context {}',
    'android/net/Uri.java': '''package android.net;
public final class Uri {
  private final String value;
  private Uri(String value) { this.value = value; }
  public static Uri parse(String value) { return new Uri(value); }
  public String toString() { return value; }
}''',
    'android/content/Intent.java': '''package android.content;
import android.net.Uri;
public final class Intent {
  public static final String ACTION_VIEW = "android.intent.action.VIEW";
  public static final int FLAG_ACTIVITY_NEW_TASK = 0x10000000;
  public static final int FLAG_ACTIVITY_CLEAR_TASK = 0x00008000;
  public static final int FLAG_ACTIVITY_CLEAR_TOP = 0x04000000;
  public static final int FLAG_ACTIVITY_SINGLE_TOP = 0x20000000;
  public Class<?> target;
  public String action;
  public Uri data;
  public int flags;
  public String hostileExtra;
  public Intent(Context context, Class<?> target) { this.target = target; }
  public Intent setAction(String action) { this.action = action; return this; }
  public Intent setData(Uri data) { this.data = data; return this; }
  public Intent addFlags(int flags) { this.flags |= flags; return this; }
  public Intent setFlags(int flags) { this.flags = flags; return this; }
}''',
    'android/app/Activity.java': '''package android.app;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
public class Activity extends Context {
  public static int incomingReads;
  public static Intent outgoing;
  public boolean finished;
  protected void onCreate(Bundle state) {}
  public Intent getIntent() {
    incomingReads++;
    throw new AssertionError("Do not inspect or forward an external shortcut intent");
  }
  public void startActivity(Intent intent) {
    outgoing = intent;
    invalid.noteonce.lab.r110.ShortcutHarness.forward(intent);
  }
  public void finish() { finished = true; }
}''',
    'invalid/noteonce/lab/r110/MainActivity.java': '''package invalid.noteonce.lab.r110;
public class MainActivity extends android.app.Activity {}''',
    'invalid/noteonce/lab/r110/ShortcutHarness.java': '''package invalid.noteonce.lab.r110;
import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import java.lang.reflect.Method;
import java.util.LinkedHashMap;
import java.util.Map;
public final class ShortcutHarness {
  private static Object document;
  private static Map<String, String> drafts;
  private static int newDocuments;
  private static String delivered;
  private static void createMain() {
    document = new Object();
    drafts = new LinkedHashMap<>();
    newDocuments++;
  }
  public static void forward(Intent intent) {
    check(intent.target == MainActivity.class, "explicit own MainActivity only");
    check(Intent.ACTION_VIEW.equals(intent.action), "VIEW only");
    check("noteonce-r110://today".equals(String.valueOf(intent.data)), "fixed today only");
    check(intent.hostileExtra == null, "external extras must not be copied");
    check((intent.flags & Intent.FLAG_ACTIVITY_CLEAR_TASK) == 0, "no CLEAR_TASK forwarding");
    int expected = Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP |
        Intent.FLAG_ACTIVITY_SINGLE_TOP;
    check(intent.flags == expected, "bounded reuse flags");
    // MainActivity is singleTask. A non-clearing explicit launch reuses its task.
    if (document == null) createMain();
    delivered = String.valueOf(intent.data);
  }
  private static void check(boolean value, String message) {
    if (!value) throw new AssertionError(message);
  }
  public static void main(String[] args) throws Exception {
    String mode = args[0], target = args[1], affinity = args[2];
    boolean warm = mode.equals("warm");
    Object original = null;
    if (warm) {
      createMain(); original = document;
      drafts.put("yesterday", "unsent yesterday");
      drafts.put("today", "unsent today");
    }
    // Static shortcut first intent: NEW_TASK|CLEAR_TASK|TASK_ON_HOME, observed
    // as 0x1000c000. CLEAR_TASK clears the selected affinity before onCreate.
    int launcherFlags = 0x1000c000;
    if ((launcherFlags & Intent.FLAG_ACTIVITY_CLEAR_TASK) != 0 &&
        affinity.equals("invalid.noteonce.lab.r110")) {
      document = null; drafts = null;
    }
    Activity bridge = null;
    if (target.equals(MainActivity.class.getName())) {
      createMain(); delivered = "noteonce-r110://today";
    } else {
      Class<?> cls = Class.forName(target);
      bridge = (Activity) cls.getDeclaredConstructor().newInstance();
      Method create = cls.getDeclaredMethod("onCreate", Bundle.class);
      create.setAccessible(true);
      create.invoke(bridge, new Object[] {null});
    }
    if (warm) {
      check(document == original, "static shortcut replaced the warm document");
      check(drafts.size() == 2 && "unsent today".equals(drafts.get("today")) &&
          "unsent yesterday".equals(drafts.get("yesterday")), "drafts lost");
      check(newDocuments == 1, "unexpected second MainActivity document");
    } else {
      check(document != null && newDocuments == 1, "cold launch must create MainActivity");
    }
    check("noteonce-r110://today".equals(delivered), "today was not delivered");
    check(bridge != null && bridge.finished, "invisible trampoline must finish");
    check(Activity.incomingReads == 0, "untrusted incoming intent was read");
    System.out.println("PASS " + mode + " static flags=0x1000c000");
  }
}''',
}


class ShortcutRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='noteonce-shortcut-')
        cls.root = Path(cls.temp.name)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.javac = shutil.which('javac')
        cls.java = shutil.which('java')
        if not cls.javac or not cls.java:
            raise RuntimeError('JDK17+ javac/java required for native shortcut host regression')
        # Execute the actual overlay once on a fresh, minimal generated template.
        shutil.copy(APP / 'app.json', cls.root / 'app.json')
        main = cls.root / 'android/app/src/main'
        (main / 'res/xml').mkdir(parents=True)
        (main / 'res/xml/open_today_info.xml').write_text('expo_widgets_initial_layout')
        (main / 'AndroidManifest.xml').write_text(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
            '<application><activity android:name=".MainActivity" '
            'android:launchMode="singleTask"></activity></application></manifest>')
        (cls.root / 'android/app/build.gradle').write_text(
            'android { defaultConfig { minSdkVersion rootProject.ext.minSdkVersion } '
            'buildTypes { release { signingConfig signingConfigs.debug } } }')
        subprocess.run(['node', str(APP / 'native/prepare.cjs'), 'android'],
                       cwd=cls.root, check=True, capture_output=True, text=True)
        cls.manifest = ET.parse(main / 'AndroidManifest.xml').getroot()
        shortcut = ET.parse(main / 'res/xml/shortcuts.xml').getroot()
        cls.target = shortcut.find('shortcut/intent').get(ANDROID + 'targetClass')
        cls.main = main
        for name, content in STUBS.items():
            file = cls.root / 'src' / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content)
        actual = list((main / 'java').rglob('OpenTodayShortcutActivity.java'))
        sources = [str(f) for f in (cls.root / 'src').rglob('*.java')] + list(map(str, actual))
        cls.classes = cls.root / 'classes'
        subprocess.run([cls.javac, '-d', str(cls.classes), *sources],
                       check=True, capture_output=True, text=True)

    def target_activity(self):
        for activity in self.manifest.findall('application/activity'):
            name = activity.get(ANDROID + 'name')
            if (PACKAGE + name if name.startswith('.') else name) == self.target:
                return activity
        self.fail('shortcut target must be a generated registered activity')

    def run_launch(self, mode):
        activity = self.target_activity()
        affinity = activity.get(ANDROID + 'taskAffinity', PACKAGE)
        result = subprocess.run([self.java, '-cp', str(self.classes),
                                 PACKAGE + '.ShortcutHarness', mode, self.target, affinity],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_static_launcher_clear_task_preserves_warm_document_and_drafts(self):
        self.run_launch('warm')

    def test_cold_launch_routes_only_today_and_finishes_without_reading_input(self):
        self.run_launch('cold')

    def test_generated_bridge_has_separate_empty_affinity_and_no_visible_ui(self):
        self.assertNotEqual(self.target, PACKAGE + '.MainActivity')
        activity = self.target_activity()
        for key, value in {'taskAffinity': '', 'theme': '@android:style/Theme.NoDisplay',
                           'exported': 'true', 'noHistory': 'true',
                           'excludeFromRecents': 'true'}.items():
            self.assertEqual(activity.get(ANDROID + key), value, key)
        self.assertEqual(activity.findall('intent-filter'), [])
        main = self.manifest.find('application/activity')
        self.assertEqual(main.get(ANDROID + 'name'), '.MainActivity')
        self.assertEqual(main.get(ANDROID + 'launchMode'), 'singleTask')


if __name__ == '__main__':
    unittest.main(verbosity=2)
