package invalid.noteonce.lab.r110.availabilitytest;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import com.google.mlkit.genai.common.GenAiException;
import com.google.mlkit.genai.prompt.Generation;
import com.google.mlkit.genai.prompt.GenerativeModel;
import com.google.mlkit.genai.prompt.java.GenerativeModelFutures;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/** Lab test APK only. No Activity, RN, WebView, notes, prompt, file or network API. */
public final class SdkStatusInstrumentation extends Instrumentation {
  private static final String TARGET = "invalid.noteonce.lab.r110";
  private static final String TEST = "invalid.noteonce.lab.r110.availabilitytest";
  private static final AtomicBoolean CLAIMED = new AtomicBoolean();
  private static final AtomicInteger SDK_REQUESTS = new AtomicInteger();
  private boolean unexpectedArguments;

  @Override public void onCreate(Bundle arguments) {
    super.onCreate(arguments);
    unexpectedArguments = arguments != null && !arguments.isEmpty();
    start();
  }

  private boolean permitted() {
    Context target = getTargetContext();
    Context test = getContext();
    return !unexpectedArguments && target != null && test != null
      && TARGET.equals(target.getPackageName()) && TEST.equals(test.getPackageName())
      && (target.getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0
      && (test.getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0
      && target.getPackageManager().checkSignatures(TARGET, TEST) == PackageManager.SIGNATURE_MATCH
      && target.getApplicationContext() != null;
  }

  private static ProbeCore.Client sdkClient() {
    final GenerativeModel model = Generation.INSTANCE.getClient();
    return new ProbeCore.Client() {
      public Future<Integer> checkStatus() {
        SDK_REQUESTS.incrementAndGet();
        return GenerativeModelFutures.from(model).checkStatus();
      }
      public void close() { model.close(); }
    };
  }

  private static ProbeCore.Failure classify(Throwable error) {
    // Bounded cause inspection only; never messages, class names, or toString().
    Throwable cause = error;
    for (int depth = 0; cause != null && depth < 4; depth++) {
      if (cause instanceof GenAiException) {
        return new ProbeCore.Failure(true, ((GenAiException) cause).getErrorCode());
      }
      Throwable next = cause.getCause();
      if (next == cause) break;
      cause = next;
    }
    return new ProbeCore.Failure(false, null);
  }

  @Override public void onStart() {
    ProbeCore.Result result;
    boolean operationStarted = false;
    try {
      if (!CLAIMED.compareAndSet(false, true) || !permitted()) {
        result = ProbeCore.skipped("GUARD_REJECTED");
      } else if (Build.VERSION.SDK_INT < 31) {
        result = ProbeCore.skipped("SDK_TOO_OLD");
      } else {
        operationStarted = true;
        result = ProbeCore.run(SdkStatusInstrumentation::sdkClient,
          SdkStatusInstrumentation::classify, 4500, 500);
      }
    } catch (Throwable notReported) {
      // Framework/linkage failure is bounded too; never print target exceptions.
      result = operationStarted ? ProbeCore.unconfirmedFailure(SDK_REQUESTS.get())
        : ProbeCore.unstartedFailure();
    }
    Bundle status = new Bundle();
    status.putString("sdkProbe", result.toJson());
    sendStatus(0, status);
    Bundle end = new Bundle();
    end.putString("scope", "SDK-only; no inference or historical root-cause proof");
    finish(Activity.RESULT_OK, end);
  }
}
