package expo.modules.notemind

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import expo.modules.interfaces.permissions.PermissionsStatus
import expo.modules.kotlin.AppContext
import expo.modules.kotlin.exception.CodedException
import java.io.File
import kotlin.coroutines.resume
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

// 語音試用：錄一段話，交給 TinyASR 在手機上轉成文字。錄音只放在記憶體，不寫成檔案，轉完就丟。
object Voice {
  private const val RATE = 16000
  private const val LONGEST = 30
  private val native = runCatching { System.loadLibrary("notevoice") }.isSuccess

  @Volatile private var recording = false
  private var worker: Thread? = null
  @Volatile private var heard = ShortArray(0)

  @JvmStatic external fun transcribe(pcm: FloatArray, language: String, model: String, vad: String, threads: Int): ByteArray

  fun about(): String =
    JSONObject().put("state", "device").put("os", "Android " + Build.VERSION.RELEASE).put("machine", Build.MANUFACTURER + " " + Build.MODEL).toString()

  fun refuse(input: String): String = throw CodedException("unavailable " + input.length)

  suspend fun handle(app: AppContext, action: String, arg: String): String {
    val context = app.reactContext ?: throw CodedException("missing")
    return when (action) {
      "status" -> JSONObject().put("tiny", native).put("second", "").put("longest", LONGEST).toString()
      "start" -> { start(app, context); "" }
      "stop" -> JSONObject().put("seconds", stop()).toString()
      "tiny" -> tiny(context, arg)
      "clear" -> { stop(); heard = ShortArray(0); "" }
      else -> throw CodedException("unsupported")
    }
  }

  private suspend fun allowed(app: AppContext, context: Context): Boolean {
    if (context.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) return true
    val asker = app.permissions ?: return false
    return suspendCancellableCoroutine { done ->
      asker.askForPermissions({ result ->
        if (done.isActive) done.resume(result[Manifest.permission.RECORD_AUDIO]?.status == PermissionsStatus.GRANTED)
      }, Manifest.permission.RECORD_AUDIO)
    }
  }

  @SuppressLint("MissingPermission")
  private suspend fun start(app: AppContext, context: Context) {
    if (!allowed(app, context)) throw CodedException("denied")
    if (recording) throw CodedException("busy")
    val least = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
    if (least <= 0) throw CodedException("empty")
    val record = AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, maxOf(least, RATE))
    if (record.state != AudioRecord.STATE_INITIALIZED) { record.release(); throw CodedException("busy") }
    val all = ShortArray(RATE * LONGEST)
    heard = ShortArray(0)
    recording = true
    record.startRecording()
    worker = Thread {
      val chunk = ShortArray(RATE / 10)
      var used = 0
      try {
        while (recording && used < all.size) {
          val n = record.read(chunk, 0, minOf(chunk.size, all.size - used))
          if (n <= 0) break
          System.arraycopy(chunk, 0, all, used, n)
          used += n
        }
      } finally {
        runCatching { record.stop() }
        record.release()
        heard = all.copyOf(used)
        recording = false
      }
    }.also { it.start() }
  }

  private fun stop(): Double {
    recording = false
    worker?.join(2000)
    worker = null
    return Math.round(heard.size * 100.0 / RATE) / 100.0
  }

  // 模型放在 App 裡，第一次用時複製到 App 自己的資料夾，之後直接讀。
  private fun models(context: Context): Pair<String, String> {
    val folder = File(context.noBackupFilesDir, "voice").apply { mkdirs() }
    val paths = listOf("zh.tzf", "silero_vad.onnx").map { name ->
      val file = File(folder, name)
      if (!file.exists()) {
        val part = File(folder, "$name.part")
        context.assets.open(name).use { from -> part.outputStream().use { to -> from.copyTo(to) } }
        if (!part.renameTo(file)) throw CodedException("missing")
      }
      file.absolutePath
    }
    return Pair(paths[0], paths[1])
  }

  private suspend fun tiny(context: Context, language: String): String {
    if (language != "zh-Hant" && language != "zh-Hans") throw CodedException("unsupported")
    if (!native) throw CodedException("missing")
    val samples = heard
    if (samples.size < RATE / 10) throw CodedException("empty")
    return withContext(Dispatchers.Default) {
      val paths = runCatching { models(context) }.getOrElse { throw CodedException("missing") }
      val pcm = FloatArray(samples.size) { samples[it] / 32768f }
      val threads = Runtime.getRuntime().availableProcessors().coerceIn(1, 4)
      val began = System.nanoTime()
      val raw = transcribe(pcm, language, paths.first, paths.second, threads)
      val ms = (System.nanoTime() - began) / 1_000_000
      val body = if (raw.size > 1) String(raw, 1, raw.size - 1, Charsets.UTF_8) else ""
      if (raw.isEmpty() || raw[0] != '1'.code.toByte()) throw CodedException(body.ifEmpty { "failed" }.take(160))
      val text = StringBuilder()
      for (line in body.lineSequence()) {
        if (line.isBlank()) continue
        val pieces = JSONArray(line)
        for (i in 0 until pieces.length()) text.append(pieces.getJSONObject(i).optString("text"))
      }
      JSONObject().put("text", text.toString()).put("ms", ms).put("seconds", samples.size.toDouble() / RATE).put("threads", threads).toString()
    }
  }
}
