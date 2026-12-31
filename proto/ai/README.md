# 手機內建 AI 原型

不進 1.1.0。首發版的檔案一個字都不改，疊加只做在 `stage.py` 產出的副本上，識別是另一個 App（`com.pcedison.noteonce.ai`）。

| 位置 | 內容 |
| --- | --- |
| `engine/dates.js` | 日期換算，繁簡英 |
| `engine/find.js` | 找記事。模型只想出可能的寫法、判斷哪幾則真的回答了問題。日期、次數、金額、間隔由程式算，每個答案附來源。沒有改記事的功能 |
| `engine/make.js` | 一句話記下來並提醒。記事先照原樣存好，再提議「移到哪一天、幾點提醒」，使用者按了才改，按了也能復原。模型只判斷這句是不是在安排之後的事，並抄出事情本身；哪一天、幾點由程式從原句算，模型改寫或丟字時整句照舊 |
| `engine/remind.js` | 主動提醒。模型只把記事讀成「是什麼、答應誰、會不會一再發生、錯過有沒有損失」。到期、週期、延期與每天三件的順序由程式算 |
| `voice/` | 語音試用。錄一段話，同一段錄音分別交給 TinyASR（Telegram 的離線辨識，Apache 2.0，固定在一個提交）和 Apple 內建辨識，各轉一次來比較。兩邊都只在手機上辨識，錄音轉完就刪。`build.sh` 把 TinyASR 編成 iPhone 用的程式庫，`spoken.sh` 在 Mac 上用系統語音唸十句給真的模型聽 |
| `bank/` | 虛構記事與題庫。`D` 開發時看得到，`S` 封存只在驗收時用。`make.*.txt` 是一句話建立提醒的題目 |
| `native/`、`app/` | 橋接 Apple Foundation Models 與畫面 |
| `mac/` | 在 Mac 上考同一份題庫 |
| `phone/`、`pack.py` | 給使用者自己安裝的資料夾 |

- `node --test proto/ai/test/*.test.cjs`：程式的計算。
- `node proto/ai/bank/baseline.cjs`：不用 AI 的模糊搜尋得分，是比較的底線。
- `python3 proto/ai/stage.py <全新目錄>`，再跑 `proto/ai/qa/page.py`：畫面。模型是替身，不代表 AI 準不準。
- 模擬器與 GitHub 主機沒有內建模型，只能證明能編譯、能打開。準確度要在支援的 iPhone 上量。

題目裡沒有寫死的問題種類或觸發詞。看過封存題的逐題結果後，那一份就不能再當驗收用。
