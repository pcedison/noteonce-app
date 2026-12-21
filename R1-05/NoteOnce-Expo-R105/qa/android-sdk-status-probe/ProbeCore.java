package invalid.noteonce.lab.r110.availabilitytest;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.CancellationException;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

/** No Android, SDK, prompt, storage or network API. One bounded operation only. */
public final class ProbeCore {
  private ProbeCore() {}

  public interface Client {
    Future<Integer> checkStatus() throws Exception;
    void close() throws Exception;
  }
  public interface Factory { Client create() throws Exception; }
  public interface Classifier { Failure classify(Throwable failure); }
  public static final class Failure {
    public final boolean genAi;
    public final Integer code;
    public Failure(boolean genAi, Integer code) { this.genAi = genAi; this.code = code; }
  }

  private static final Set<Integer> ERROR_CODES = new HashSet<>(Arrays.asList(
    0, 4, 7, 8, 9, 11, 12, -100, 15, 16, 27, 30, 501, 604,
    -101, -102, -103, -104, -105, -106, -107
  ));

  public static final class Result {
    public final String outcome, featureStatus, closeOutcome;
    public final Integer featureStatusInt, genAiErrorCode;
    public final long elapsedMs;
    public final boolean workerTerminated;
    public final int requestCount;

    private Result(String outcome, Integer status, Integer code, long elapsedMs,
                   String closeOutcome, boolean workerTerminated, int requestCount) {
      this.outcome = outcome;
      this.featureStatusInt = outcome.equals("STATUS") ? status : null;
      this.featureStatus = featureStatusInt == null ? null : statusName(featureStatusInt);
      this.genAiErrorCode = outcome.equals("GENAI_ERROR") && ERROR_CODES.contains(code) ? code : null;
      this.elapsedMs = elapsedMs;
      this.closeOutcome = closeOutcome;
      this.workerTerminated = workerTerminated;
      this.requestCount = requestCount;
    }

    /** Values are closed constants, numeric fields, or null; no Throwable text. */
    public String toJson() {
      return "{\"schema\":1,\"boundary\":\"sdk-only\","
        + "\"sdk\":\"genai-prompt:1.0.0-beta4\",\"config\":\"default\","
        + "\"operation\":\"checkStatus\",\"outcome\":\"" + outcome + "\","
        + "\"featureStatus\":" + (featureStatus == null ? "null" : "\"" + featureStatus + "\"") + ","
        + "\"featureStatusInt\":" + featureStatusInt + ",\"genAiErrorCode\":" + genAiErrorCode + ","
        + "\"elapsedMs\":" + elapsedMs + ",\"closeOutcome\":\"" + closeOutcome + "\","
        + "\"workerTerminated\":" + workerTerminated + ",\"requestCount\":" + requestCount + "}";
    }
  }

  private static final class Observation {
    final String outcome;
    final Integer status, code;
    Observation(String outcome, Integer status, Integer code) {
      this.outcome = outcome; this.status = status; this.code = code;
    }
  }

  private static String statusName(int status) {
    // Actual pinned beta4 FeatureStatus int constants, checked by runner too.
    switch (status) {
      case 0: return "UNAVAILABLE";
      case 1: return "DOWNLOADABLE";
      case 2: return "DOWNLOADING";
      case 3: return "AVAILABLE";
      default: return "UNRECOGNIZED";
    }
  }

  public static Result skipped(String outcome) {
    if (!outcome.equals("SDK_TOO_OLD") && !outcome.equals("GUARD_REJECTED")) {
      throw new IllegalArgumentException("Invalid skipped outcome");
    }
    return new Result(outcome, null, null, 0, "NOT_CREATED", true, 0);
  }

  public static Result unstartedFailure() {
    return new Result("OTHER_ERROR", null, null, 0, "NOT_CREATED", true, 0);
  }

  public static Result unconfirmedFailure(int requestCount) {
    return new Result("OTHER_ERROR", null, null, 0, "UNCONFIRMED", false,
      Math.min(1, Math.max(0, requestCount)));
  }

  private static Observation failure(Throwable error, Classifier classifier) {
    try {
      Failure classified = classifier.classify(error);
      if (classified != null && classified.genAi) {
        return new Observation("GENAI_ERROR", null, classified.code);
      }
    } catch (RuntimeException ignored) {
      // A classifier failure never exposes text or becomes an available status.
    }
    return new Observation("OTHER_ERROR", null, null);
  }

  private static void cancel(AtomicReference<Future<Integer>> request) {
    Future<Integer> future = request.get();
    if (future != null) future.cancel(true); // Only this exact request.
  }

  public static Result run(Factory factory, Classifier classifier,
                           long deadlineMs, long cleanupBudgetMs) {
    if (deadlineMs < 1 || deadlineMs > 4500 || cleanupBudgetMs < 1 || cleanupBudgetMs > 500) {
      throw new IllegalArgumentException("Probe budgets out of bounds");
    }
    long start = System.nanoTime();
    long deadline = start + TimeUnit.MILLISECONDS.toNanos(deadlineMs);
    AtomicReference<Future<Integer>> request = new AtomicReference<>();
    AtomicReference<String> closed = new AtomicReference<>("NOT_CREATED");
    AtomicInteger calls = new AtomicInteger();
    ExecutorService worker = Executors.newSingleThreadExecutor(task -> {
      Thread thread = new Thread(task, "NoteOnce-sdk-status-probe");
      thread.setDaemon(true);
      return thread;
    });
    Future<Observation> operation = worker.submit(() -> {
      Client client = null;
      try {
        client = factory.create();
        if (client == null) return new Observation("OTHER_ERROR", null, null);
        closed.set("UNCONFIRMED");
        long remaining = deadline - System.nanoTime();
        if (remaining <= 0) return new Observation("OWN_TIMEOUT", null, null);
        calls.incrementAndGet();
        Future<Integer> future = client.checkStatus();
        request.set(future);
        if (future == null) return new Observation("OTHER_ERROR", null, null);
        remaining = deadline - System.nanoTime();
        if (remaining <= 0) { cancel(request); return new Observation("OWN_TIMEOUT", null, null); }
        Integer status = future.get(remaining, TimeUnit.NANOSECONDS);
        return new Observation(status == null ? "OTHER_ERROR" : "STATUS", status, null);
      } catch (TimeoutException timeout) {
        cancel(request);
        return new Observation("OWN_TIMEOUT", null, null);
      } catch (InterruptedException interrupted) {
        cancel(request);
        Thread.currentThread().interrupt();
        return new Observation("CANCELLED", null, null);
      } catch (CancellationException cancelled) {
        return new Observation("CANCELLED", null, null);
      } catch (ExecutionException error) {
        return failure(error.getCause(), classifier);
      } catch (Exception error) {
        return failure(error, classifier);
      } finally {
        if (client != null) {
          try { client.close(); closed.set("CLOSED"); }
          catch (Exception ignored) { closed.set("FAILED"); }
        }
      }
    });

    Observation observed;
    boolean interrupted = false;
    try {
      long remaining = Math.max(1, deadline - System.nanoTime());
      observed = operation.get(remaining, TimeUnit.NANOSECONDS);
    } catch (TimeoutException timeout) {
      operation.cancel(true); // Own FutureTask only; SDK cancel stays on worker.
      observed = new Observation("OWN_TIMEOUT", null, null);
    } catch (InterruptedException cancellation) {
      interrupted = true;
      operation.cancel(true);
      observed = new Observation("CANCELLED", null, null);
    } catch (CancellationException cancellation) {
      observed = new Observation("CANCELLED", null, null);
    } catch (ExecutionException error) {
      // Worker already classifies ordinary SDK exceptions. An uncaught failure
      // must not call an SDK classifier or other SDK method on the controller.
      observed = new Observation("OTHER_ERROR", null, null);
    } finally {
      worker.shutdownNow(); // Only our one executor; never other process groups.
    }

    boolean terminated;
    try { terminated = worker.awaitTermination(cleanupBudgetMs, TimeUnit.MILLISECONDS); }
    catch (InterruptedException cancellation) { interrupted = true; terminated = worker.isTerminated(); }
    if (interrupted) Thread.currentThread().interrupt();
    String cleanup = closed.get();
    if (!terminated && !cleanup.equals("FAILED")) cleanup = "UNCONFIRMED";
    return new Result(observed.outcome, observed.status, observed.code,
      Math.max(0, TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start)),
      cleanup, terminated, calls.get());
  }
}
