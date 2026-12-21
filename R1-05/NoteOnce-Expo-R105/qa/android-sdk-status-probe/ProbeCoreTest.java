package invalid.noteonce.lab.r110.availabilitytest;

import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

/** Pure JVM tests. Prepared now; javac/java execution requires the later handoff. */
public final class ProbeCoreTest {
  private static void require(boolean value, String label) {
    if (!value) throw new AssertionError(label);
  }

  private static final class FakeClient implements ProbeCore.Client {
    final Future<Integer> future;
    final AtomicInteger calls = new AtomicInteger();
    final AtomicInteger closes = new AtomicInteger();
    boolean failClose;
    FakeClient(Future<Integer> future) { this.future = future; }
    public Future<Integer> checkStatus() { calls.incrementAndGet(); return future; }
    public void close() {
      closes.incrementAndGet();
      if (failClose) throw new IllegalStateException("must never enter output");
    }
  }

  private static ProbeCore.Result run(FakeClient client) {
    return ProbeCore.run(() -> client, failure -> new ProbeCore.Failure(false, null), 200, 300);
  }

  public static void main(String[] args) throws Exception {
    String[] names = {"UNAVAILABLE", "DOWNLOADABLE", "DOWNLOADING", "AVAILABLE"};
    for (int value = 0; value < 4; value++) {
      FakeClient client = new FakeClient(CompletableFuture.completedFuture(value));
      ProbeCore.Result result = run(client);
      require(result.outcome.equals("STATUS"), "status outcome");
      require(result.featureStatus.equals(names[value]), "pinned status mapping");
      require(result.featureStatusInt == value, "actual integer retained");
      require(client.calls.get() == 1 && client.closes.get() == 1, "one call and one close");
      require(result.workerTerminated && result.closeOutcome.equals("CLOSED"), "cleanup complete");
    }

    ProbeCore.Result unknown = run(new FakeClient(CompletableFuture.completedFuture(984)));
    require(unknown.featureStatus.equals("UNRECOGNIZED") && unknown.featureStatusInt == 984, "unknown not invented");

    CompletableFuture<Integer> failed = new CompletableFuture<>();
    failed.completeExceptionally(new IllegalArgumentException("secret-shaped text must stay private"));
    FakeClient client = new FakeClient(failed);
    ProbeCore.Result typed = ProbeCore.run(() -> client, failure -> new ProbeCore.Failure(true, 604), 200, 300);
    require(typed.outcome.equals("GENAI_ERROR") && typed.genAiErrorCode == 604, "typed SDK failure");
    require(!typed.toJson().contains("secret") && !typed.toJson().contains("message"), "no exception text");
    ProbeCore.Result unknownCode = ProbeCore.run(() -> new FakeClient(failed), failure -> new ProbeCore.Failure(true, 999999), 200, 300);
    require(unknownCode.outcome.equals("GENAI_ERROR") && unknownCode.genAiErrorCode == null, "unknown SDK error closed");
    require(run(new FakeClient(failed)).outcome.equals("OTHER_ERROR"), "other error separate");

    AtomicInteger factoryCalls = new AtomicInteger();
    ProbeCore.Result factory = ProbeCore.run(() -> {
      factoryCalls.incrementAndGet(); throw new IllegalStateException("private");
    }, failure -> new ProbeCore.Failure(false, null), 200, 300);
    require(factoryCalls.get() == 1 && factory.requestCount == 0, "factory not retried");
    require(factory.closeOutcome.equals("NOT_CREATED"), "cannot close missing client");

    FakeClient closeFail = new FakeClient(CompletableFuture.completedFuture(3));
    closeFail.failClose = true;
    ProbeCore.Result cleanup = run(closeFail);
    require(cleanup.outcome.equals("STATUS") && cleanup.closeOutcome.equals("FAILED"), "close failure does not mask status");

    CompletableFuture<Integer> never = new CompletableFuture<>();
    FakeClient timed = new FakeClient(never);
    ProbeCore.Result timeout = ProbeCore.run(() -> timed, failure -> new ProbeCore.Failure(false, null), 30, 300);
    require(timeout.outcome.equals("OWN_TIMEOUT") && never.isCancelled(), "own deadline cancels own future");
    require(timed.calls.get() == 1 && timed.closes.get() == 1, "timeout close once");

    CountDownLatch entered = new CountDownLatch(1);
    CompletableFuture<Integer> wait = new CompletableFuture<>();
    FakeClient cancelled = new FakeClient(wait);
    AtomicReference<ProbeCore.Result> cancelledResult = new AtomicReference<>();
    Thread caller = new Thread(() -> cancelledResult.set(ProbeCore.run(() -> {
      entered.countDown(); return cancelled;
    }, failure -> new ProbeCore.Failure(false, null), 2000, 300)));
    caller.start(); require(entered.await(1, TimeUnit.SECONDS), "worker entered");
    caller.interrupt(); caller.join(1500);
    require(!caller.isAlive() && cancelledResult.get().outcome.equals("CANCELLED"), "external cancellation separate");
    require(wait.isCancelled() && cancelled.closes.get() == 1, "external cancellation cleanup");

    // A malicious/blocked SDK cancel must not run on the controller thread.
    CountDownLatch releaseCancel = new CountDownLatch(1);
    CountDownLatch cancelEntered = new CountDownLatch(1);
    Future<Integer> blockingCancel = new Future<Integer>() {
      public boolean cancel(boolean ignored) {
        cancelEntered.countDown();
        boolean done = false;
        while (!done) {
          try { releaseCancel.await(); done = true; }
          catch (InterruptedException again) { /* Deliberately uncooperative SDK. */ }
        }
        return true;
      }
      public boolean isCancelled() { return false; }
      public boolean isDone() { return false; }
      public Integer get() throws InterruptedException {
        new CountDownLatch(1).await(); return null;
      }
      public Integer get(long waitTime, TimeUnit unit) throws InterruptedException, TimeoutException {
        new CountDownLatch(1).await(waitTime, unit); throw new TimeoutException();
      }
    };
    AtomicReference<ProbeCore.Result> blockingResult = new AtomicReference<>();
    Thread blockedController = new Thread(() -> blockingResult.set(ProbeCore.run(
      () -> new FakeClient(blockingCancel), failure -> new ProbeCore.Failure(false, null), 30, 30)));
    boolean controllerBounded;
    try {
      blockedController.start();
      require(cancelEntered.await(1, TimeUnit.SECONDS), "SDK cancel exercised");
      blockedController.join(1000);
      controllerBounded = !blockedController.isAlive();
    } finally { releaseCancel.countDown(); blockedController.join(1000); }
    require(controllerBounded, "controller bounded despite SDK cancel");
    ProbeCore.Result cancelBlocked = blockingResult.get();
    require(cancelBlocked != null && !cancelBlocked.workerTerminated && cancelBlocked.closeOutcome.equals("UNCONFIRMED"), "blocked cancel is incomplete");

    CountDownLatch releaseClose = new CountDownLatch(1);
    long began = System.nanoTime();
    try {
      ProbeCore.Result closeBlocked = ProbeCore.run(() -> new ProbeCore.Client() {
        public Future<Integer> checkStatus() { return CompletableFuture.completedFuture(3); }
        public void close() {
          boolean done = false;
          while (!done) {
            try { releaseClose.await(); done = true; }
            catch (InterruptedException again) { /* Deliberately uncooperative SDK. */ }
          }
        }
      }, failure -> new ProbeCore.Failure(false, null), 30, 30);
      require(TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - began) < 1000, "controller bounded despite SDK close");
      require(!closeBlocked.workerTerminated && closeBlocked.closeOutcome.equals("UNCONFIRMED"), "blocked close is incomplete");
    } finally { releaseClose.countDown(); }

    ProbeCore.Result skipped = ProbeCore.skipped("SDK_TOO_OLD");
    require(skipped.requestCount == 0 && skipped.closeOutcome.equals("NOT_CREATED"), "unsupported no SDK work");
    System.out.println("ProbeCoreTest: prepared core checks passed; no SDK or Android executed");
  }
}
