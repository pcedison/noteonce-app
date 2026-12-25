import Foundation
import Vision

/// 讀出一張截圖上看得見的字，只供 run.py 操作 App 讀不到內容的系統畫面。
/// 每行一筆：左、上、寬、高（佔整張圖的比例，由左上角起算）與文字，以 Tab 分隔。
func show(_ box: CGRect, _ text: String) {
    print(box.minX, 1 - box.maxY, box.width, box.height, text, separator: "\t")
}

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
// 選檔畫面跟著 App 的語言。只給英文時，中文會被讀成形狀相近的字母，或整段略過。
request.recognitionLanguages = ["zh-Hant", "en-US"]
request.usesLanguageCorrection = false
// GitHub 的主機是虛擬機，不一定有能用的繪圖與神經網路引擎。
request.usesCPUOnly = true
try VNImageRequestHandler(url: URL(fileURLWithPath: CommandLine.arguments[1]), options: [:]).perform([request])
for item in request.results ?? [] {
    guard let best = item.topCandidates(1).first else { continue }
    let text = best.string
    show(item.boundingBox, text)
    // 同一列的幾個按鈕可能被讀成一行，另外逐字列出。
    let words = text.split(separator: " ")
    guard words.count > 1 else { continue }
    for word in words {
        if let part = try? best.boundingBox(for: word.startIndex..<word.endIndex) {
            show(part.boundingBox, String(word))
        }
    }
}
