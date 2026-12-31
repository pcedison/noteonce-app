// 語音試用：錄一段話，同一段錄音分別交給 TinyASR 和 Apple 內建辨識各轉一次，方便比較。
// 錄音只放在 App 的暫存檔，轉完就刪。兩邊都只在手機上辨識：Apple 這邊若不能在手機上做就直接說不行，不會改走網路。
import AVFoundation
import Foundation
import Speech

enum VoiceError: LocalizedError {
  case denied, busy, empty, missing, unsupported, input
  var errorDescription: String? {
    switch self {
    case .denied: return "denied"
    case .busy: return "busy"
    case .empty: return "empty"
    case .missing: return "missing"
    case .unsupported: return "unsupported"
    case .input: return "input"
    }
  }
}

enum Voice {
  private static var recorder: AVAudioRecorder?
  private static let longest: TimeInterval = 30
  private static var file: URL { FileManager.default.temporaryDirectory.appendingPathComponent("noteonce-voice.wav") }

  static func handle(_ action: String, _ arg: String) async throws -> String {
    switch action {
    case "status":
      return text(["tiny": NoteTinyASR.available() && model() != nil, "longest": longest])
    case "start": try await start(); return ""
    case "stop": return text(["seconds": stop()])
    case "tiny": return try await tiny(arg)
    case "apple": return try await apple(arg)
    case "clear": clear(); return ""
    default: throw VoiceError.input
    }
  }

  private static func text(_ x: [String: Any]) -> String {
    String(data: (try? JSONSerialization.data(withJSONObject: x)) ?? Data("{}".utf8), encoding: .utf8) ?? "{}"
  }

  private static func model() -> (asr: String, vad: String)? {
    for bundle in [Bundle.main, Bundle(for: NoteMindModule.self)] {
      if let a = bundle.path(forResource: "zh", ofType: "tzf"), let v = bundle.path(forResource: "silero_vad", ofType: "onnx") { return (a, v) }
    }
    return nil
  }

  private static func clear() {
    recorder?.stop(); recorder = nil
    try? FileManager.default.removeItem(at: file)
  }

  private static func start() async throws {
    let allowed = await withCheckedContinuation { (c: CheckedContinuation<Bool, Never>) in
      AVAudioSession.sharedInstance().requestRecordPermission { c.resume(returning: $0) }
    }
    guard allowed else { throw VoiceError.denied }
    try await MainActor.run {
      guard recorder == nil else { throw VoiceError.busy }
      try? FileManager.default.removeItem(at: file)
      let session = AVAudioSession.sharedInstance()
      try session.setCategory(.record, mode: .measurement)
      try session.setActive(true)
      let made = try AVAudioRecorder(url: file, settings: [
        AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 16000, AVNumberOfChannelsKey: 1,
        AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false, AVLinearPCMIsBigEndianKey: false,
      ])
      guard made.record(forDuration: longest) else { throw VoiceError.busy }
      recorder = made
      NSLog("noteonce-ai voice: recording")
    }
  }

  @discardableResult private static func stop() -> Double {
    let seconds = recorder?.currentTime ?? 0
    recorder?.stop(); recorder = nil
    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    return (seconds * 100).rounded() / 100
  }

  private static func samples() throws -> [Float] {
    let audio = try AVAudioFile(forReading: file)
    let format = audio.processingFormat
    guard format.sampleRate == 16000, format.channelCount == 1, audio.length > 1600,
          let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(audio.length)) else { throw VoiceError.empty }
    try audio.read(into: buffer)
    guard let data = buffer.floatChannelData else { throw VoiceError.empty }
    return Array(UnsafeBufferPointer(start: data[0], count: Int(buffer.frameLength)))
  }

  private static func tiny(_ language: String) async throws -> String {
    guard ["zh-Hant", "zh-Hans"].contains(language) else { throw VoiceError.unsupported }
    guard NoteTinyASR.available(), let paths = model() else { throw VoiceError.missing }
    let pcm = try samples()
    var cores: Int32 = 0, size = MemoryLayout<Int32>.size
    sysctlbyname("hw.perflevel0.physicalcpu", &cores, &size, nil, 0)
    let threads = Int(min(max(cores, 1), 4))
    return try await withCheckedThrowingContinuation { done in
      DispatchQueue.global(qos: .userInitiated).async {
        let began = Date()
        do {
          let json = try pcm.withUnsafeBufferPointer { p in
            try NoteTinyASR.transcribe(p.baseAddress!, count: p.count, language: language, model: paths.asr, vad: paths.vad, threads: threads)
          }
          let pieces = (try? JSONSerialization.jsonObject(with: Data(json.utf8)) as? [[String: Any]]) ?? []
          done.resume(returning: text(["text": pieces.compactMap { $0["text"] as? String }.joined(), "ms": Int(Date().timeIntervalSince(began) * 1000),
                                       "seconds": Double(pcm.count) / 16000, "threads": threads]))
        } catch { done.resume(throwing: error) }
      }
    }
  }

  private static func apple(_ identifier: String) async throws -> String {
    guard ["zh-TW", "zh-CN", "en-US"].contains(identifier) else { throw VoiceError.unsupported }
    guard FileManager.default.fileExists(atPath: file.path) else { throw VoiceError.empty }
    let status = await withCheckedContinuation { (c: CheckedContinuation<SFSpeechRecognizerAuthorizationStatus, Never>) in
      SFSpeechRecognizer.requestAuthorization { c.resume(returning: $0) }
    }
    guard status == .authorized else { throw VoiceError.denied }
    let locale = Locale(identifier: identifier), began = Date()
    var note = ""
    #if compiler(>=6.2)
    if #available(iOS 26.0, *) {
      do {
        let said = try await modern(locale)
        return text(["text": said, "ms": Int(Date().timeIntervalSince(began) * 1000), "engine": "SpeechAnalyzer"])
      } catch { note = String(describing: error).prefix(120).description }
    }
    #endif
    let again = Date()
    let said = try await classic(locale)
    return text(["text": said, "ms": Int(Date().timeIntervalSince(again) * 1000), "engine": "SFSpeechRecognizer", "note": note])
  }

  #if compiler(>=6.2)
  // iOS 26 起的新辨識（SpeechAnalyzer）。語言資料沒裝時由系統下載，辨識本身在手機上。
  @available(iOS 26.0, *)
  private static func modern(_ locale: Locale) async throws -> String {
    guard let match = await SpeechTranscriber.supportedLocale(equivalentTo: locale) else { throw VoiceError.unsupported }
    let transcriber = SpeechTranscriber(locale: match, transcriptionOptions: [], reportingOptions: [], attributeOptions: [])
    if let request = try await AssetInventory.assetInstallationRequest(supporting: [transcriber]) { try await request.downloadAndInstall() }
    let analyzer = SpeechAnalyzer(modules: [transcriber])
    let audio = try AVAudioFile(forReading: file)
    async let heard: String = {
      var all = ""
      for try await result in transcriber.results { all += String(result.text.characters) }
      return all
    }()
    if let last = try await analyzer.analyzeSequence(from: audio) { try await analyzer.finalizeAndFinish(through: last) } else { await analyzer.cancelAndFinishNow() }
    return try await heard
  }
  #endif

  // 舊的辨識（SFSpeechRecognizer），只接受在手機上辨識。
  private static func classic(_ locale: Locale) async throws -> String {
    guard let recognizer = SFSpeechRecognizer(locale: locale), recognizer.isAvailable, recognizer.supportsOnDeviceRecognition else { throw VoiceError.unsupported }
    let request = SFSpeechURLRecognitionRequest(url: file)
    request.requiresOnDeviceRecognition = true
    request.shouldReportPartialResults = false
    request.addsPunctuation = true
    return try await withCheckedThrowingContinuation { done in
      var finished = false
      recognizer.recognitionTask(with: request) { result, error in
        guard !finished else { return }
        if let result, result.isFinal { finished = true; done.resume(returning: result.bestTranscription.formattedString) }
        else if let error { finished = true; done.resume(throwing: error) }
      }
    }
  }
}
