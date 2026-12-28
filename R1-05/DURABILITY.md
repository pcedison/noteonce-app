# R1 共用變更的持久化確認

修復目標是 [#39](https://github.com/pcedison/noteonce-app/issues/39)：未匯入的庫在新增成功後勾選，快速終止程序會回到空庫。原生 `927e5e0` 的失敗與 post-import 對照證據保留於接手工作區 `evidence/android-upgrade/q09-default-quick-{probe,result,cold}.json`，不以修後桌面結果改寫歷史。

原流程的同步 localStorage set/get 只確認瀏覽器當下所見。一般變更隨即刪除已 strict 提交的 Add 回條；回條刪除可能先落盤，而主庫仍是舊版。停止刪回條只能救新增，不能救後續完成／編輯等變更，因此需要整庫快照。

## 提交與恢復

所有 `commitChange()`／`persist()` 呼叫改為等待 Promise；包括完成、編輯、排序、刪除與復原、週期／略過、批次、外觀與偏好、日期提示及自動產生週期實例。寫入期間鎖住操作，store／renderer 保留已確認版本；成功訊息與 baseline 在 strict transaction completion 後才前進。

存檔期間按下的按鈕由 `work/taps.js` 記住，存完照順序補按，最多 12 下。補按前重新檢查可以修改、面板沒有換、按鈕還在而且可以按；存檔失敗時只留「復原」，能存了再給一次，其餘作廢。寫入的規則沒有改變，`canChange()` 的檢查都保留。

| 階段 | 可依賴的內容 |
| --- | --- |
| 準備 | 同一 readwrite strict 交易核對 journal head、完整版本 CAS、主庫前值；保存 `!restore.pending` 的 before／proposed／摘要／祖先 |
| 主庫寫入 | 更新 localStorage 並檢查當下值；這一步本身不算持久化確認 |
| 提交 | strict 交易核對 pending tag 與主庫，保存 `!mutation.committed` 完整快照，刪 pending／已吸收的 REVERT／Add 回條 |
| 回覆成功 | strict completion 後重新核對主庫，adopt 完整快照、解除操作鎖 |
| 失敗／中斷 | 原 pending/REVERT 協定恢復前版；不得盲目覆蓋有效的其他庫 |

首次空庫初始化也先在 strict 交易核對 journal 為空與主鍵不存在，再寫初始快照；不能先寫空庫再檢查其他頁面是否已提交。

Add、一般變更、匯入及 undo 共用 durable journal head：未淘汰的 REVERT、完整 mutation checkpoint、匯入 COMMIT，以及其後連續 Add 鏈。交易內檢查與 prepare 版本 CAS 在沒有 `navigator.locks` 時仍適用。舊頁不能從匯入前分支新增／編輯，也不能拿舊預覽清掉另一頁剛確認的 Add。無法證明同一分支時停止寫入。

啟動順序為 pending／restore／REVERT → mutation checkpoint → Add 回條。checkpoint 的 roots／initial 隨後續匯入轉交，避免 table.clear 丟掉祖先證明；`COMMIT.before` 始終保留原 undo 目標。只有可核對的初次起點允許從不存在的鍵恢復；未知既有庫消失時停止，不用初始空庫取代。有效而無關的其他庫保持優先，不自動以 journal 覆蓋。

30 秒與同步 LS 回讀不再作為回條刪除依據。只有同一 strict 交易已保存完整快照才能壓縮 Add 回條；Add-only 路徑保留回條至此時。prepare-only 的 `expectedJournal` 不寫入永久 COMMIT，避免連續匯入遞迴膨脹。

失敗的完整變更提案暫留記憶體，主畫面採原版，重試先讀回並核對：若已提交則對帳一次；若原庫未變才重試同一快照；若另一頁已變則只能明確取消本次提案、保留最新資料後重新編輯。編輯文字、事件與週期選項已包含在提案中，不因錯誤關閉表單就消失。未確認提案不是備份內容，也不跨程序保存。狀態列提供「放棄」，內容不合規或空間持續不足時仍能回到可寫狀態。

新增欄的草稿依日期另存 `LS_KEY + '.drafts'`，不進記事庫、備份、統計或摘要，送出或清空即移除。組字中的內容等選字完成才寫入。寫入失敗不影響記事。

草稿存兩份。網頁儲存區讀得快，但寫入後要過幾秒才真的到手機的儲存空間，這段時間程序被強制終止，剛寫的內容會少，甚至整段不見（桌面 Chromium 寫完 3 秒內終止，8 次全部不見）。所以每次修改再寫一份到同名的 IndexedDB，用 `durability:'strict'`，一次只寫一份，還沒輪到的合併成一次。兩份都帶流水號（`LS_KEY + '.drafts.turn'` 與資料庫裡的 `turn`），開啟時用較新的那份，讀取的空檔裡打的字接在後面。資料庫打不開時照舊只用網頁儲存區，最多等 2 秒，不擋開啟。舊版程式不認得第二份，會照常使用第一份。

清除草稿在記事存好之後。程序若在兩者之間終止，重開時會核對：同一天、文字相同、而且記事的建立時間不早於草稿最後編輯時間，才認定已經送出並清掉。其餘草稿一律保留。

## 儲存連線

WebKit 可能在背景回收儲存程序，舊的 IndexedDB 連線仍存在但交易一律中止（[277615](https://bugs.webkit.org/show_bug.cgi?id=277615)、[273827](https://bugs.webkit.org/show_bug.cgi?id=273827)）。每次啟動與重試都換新連線，任何非版本衝突的失敗也會丟棄舊連線。開啟逾 10 秒視為失敗。部分系統版本要重新載入頁面才會恢復，因此宿主在「重開記事」被拒或逾時時，另提供重新載入。已提交的內容與草稿都會保留，未存成的修改會取消。

## 主庫領先日誌

`writeAdd` 在 strict 交易提交前寫入主庫。交易中止或程序在此時終止，主庫會多一筆而日誌沒有回條。開機時只有逐位元證明「主庫＝日誌末端＋一筆新增」才補回條，不改寫主庫。其他差異不自動認領。

## 兩份內容、主庫遺失與無法辨識

| 情況 | 行為 |
| --- | --- |
| 主庫與日誌末端都有效，卻無法銜接 | 可讀、可搜尋、可匯出，暫停寫入。由使用者選一份，沒選的那份留作復原點 |
| 主庫消失 | 不建空庫。有可核對的副本才詢問，同意後重建 |
| 主庫無法辨識 | 原始位元組先存入獨立資料庫 `LS_KEY + '.damaged'`，同意後才以副本重建，原文可匯出 |
| 日誌為空的舊庫首次開啟 | 先建立一份完整副本，主庫不變。否則只新增過的升級使用者，日誌裡沒有既有記事 |

副本一律由日誌逐步重放並核對摘要，任何一步不符就視為沒有副本。選擇途中中斷，兩份都仍可取得。

## App 內副本

主庫與日誌都在同一個網頁來源裡。WebKit 對 App 內網頁的儲存屬盡力保存，空間不足時可能整個來源一起清掉。那時兩者同時不見，開機就分不出「第一次使用」和「資料不見了」，舊版會直接建立空庫。

每次確認存好後，宿主另存一份相同的完整內容到 App 的文件區 `noteonce-copies/`（`src/copies.js`、`work/native-copy.js`）。

| 規則 | 作法 |
| --- | --- |
| 主庫永遠優先 | 副本只在主庫消失或無法辨識、日誌也沒有可用副本時才提出，使用者同意後才重建 |
| 不悄悄建空庫 | 網頁儲存全空時先問宿主。只有宿主確認沒有任何副本檔才算第一次使用。讀不到、逾時或檔案全部損毀都會停住，由使用者選擇再試或從空白開始 |
| 不悄悄覆蓋 | 送出時附上所知的上一份摘要，宿主在開始與寫入前各核對一次。頁面只取代自己日誌歷史裡出現過的版本，其他內容走「兩份內容」的選擇畫面 |
| 中途終止不傷上一份 | 一律寫新檔，讀回逐位元核對後才淘汰舊檔，保留最近兩份。檔名含大小與 SHA-256，寫到一半的檔案不會被採用 |
| 讀不出來的檔案 | 另開一代保留，不刪除 |
| 頻率 | 變更確認後立即送出，前一份還在傳時合併成最新的一份，進背景時再確認一次。未確認的變更不送 |

iOS 進背景後網頁很快被暫停，因此內容一次交給宿主，不逐段等回覆。宿主若也來不及寫完，副本會晚一次變更，回到前景才補上。它處理的是整個網頁儲存消失，平常的中斷仍由日誌處理。

副本是明文，與主庫相同，包含標為私人的記事。剛刪除的內容會留在前一份副本，再變更一次後才淘汰。Android 專案已關閉系統備份。iOS 的文件區預設會納入使用者自己的裝置備份，是否排除尚待決定。移除 App 會一併移除副本。

`ci/native_copy.py` 以正式頁面、正式 `src/copies.js` 與真實磁碟檔案執行，涵蓋整個來源清除、宿主無回應、寫入中斷、內容竄改、兩份並存與隨機操作。檔案介面是替身，仍須在兩平台實際執行。

## 驗證

```sh
/opt/homebrew/opt/node@24/bin/node --test R1-05/work/*.test.cjs
cd R1-05/regression
/path/to/playwright-python durability.py
```

`work/durable-mutations.test.cjs` 執行實際 storage／retry-handler 原碼。測試明確分離 LS memory 與 disk，IDB strict completion 才保存 journal，crash 用全新環境啟動。包含原失敗紅測、strict acknowledgement、全庫欄位、prepare／commit／LS／末段回讀失敗、pending 中斷、post-import／undo、有效 foreign／未知 missing、stale Add／generic／import 正反向、CAS metadata 與首次初始化競態。

`regression/durability.py` 只使用一個拋棄式 Chromium profile、虛構資料、離線模式。真 UI 操作後只終止經 PID／profile 核對的自有 Chromium，再冷開比完整 raw；另測表單失敗重試、同 profile 第二頁衝突及匯入 undo。故障注入僅在這個測試瀏覽器，不進產品。

桌面與受控 crash 測試不能取代兩平台新 SHA 的無 hook 原生快速終止／離線／升級驗證；該原生回歸仍須獨立完成。這裡確認的邊界是 strict IndexedDB 提交與程序重啟，沒有宣稱任意硬體斷電或儲存設備故障都不會遺失資料。

本分支本機結果：work Node 41/41（durability 14 組）、App Node QA 22/22、單一 Chromium 11 項／0 page errors 通過。桌面明細在 `regression/proof/durability.json`，對應 HTML SHA-256 `d25e6077371cdab28f458cf992a8fd447d0d1c718349f5e3bec1044152275839`。測試用 dependency symlink 不屬提交內容；未執行 native build／安裝／VM 操作。

遠端初版 `1d15b73` 的 baseline／expo／reliability 通過，兩組 browser workflow 保留紅燈：舊 `qa/device.py`、`audit.py`、`more.py` 在 UI click 後立即讀同步 store，或連續呼叫週期產生而未 await。新產品刻意在 strict completion 前保留已確認舊版；測試必須等 `!submitting && !restoreBusy`，直接呼叫 materialize 時 await Promise。這次只修 QA 的觀察邊界，不改產品、不刪原斷言，也不以固定 sleep 等待持久化。原 CI run `50712222361`／`50712222206` 保留。

修正後本機同 embedded HTML：`qa/device.py` 的 320／360／402 三尺寸各 21 項通過；完整 `audit.py` 19 情境及 `more.py` 4 情境通過，原 q09／q11／q13／q15／q15daily 紅燈皆先單獨重測轉綠。遠端更新後的 CI 與原生驗證仍須分別核對，不能用 QA 修正取代原生資料持久化證據。

## 紀錄對不上時的出口

外部健檢（2026-12-27）發現兩條死路：Add 回條中間少一筆時，後面的新增會安靜消失，或之後永遠不能寫；回條或檢查點的摘要不符時，停在 `journal`，按重試沒有用。記事本身都還讀得出來。

- 開機後以目前主庫的摘要往回走，凡是不在這條路上的 Add 回條，就是已確認卻沒接上的新增（`strayAdds`）。正常關閉、強制終止、匯入與還原都不會留下這種回條，因為整庫快照與刪除回條在同一筆 strict 交易裡。
- 有這種回條、`journalHead` 不成立、或主庫與日誌不同又沒有可用副本時，停在 `journal`。按重試會說明目前有幾則、哪幾則沒接上，同意後才放回，並以目前記事重建檢查點。原本的日誌全部存進 `.damaged`，可匯出。
- `rebuildFromCopy`、`rebuildFromNative` 一律先確認副本合格，再取得鎖、寫入、讀回。寫不成時只收回自己剛寫的內容。

## 存檔的成本與容量

同一份內容只檢查一次、只算一次摘要（只記最近三份，字串不會變）。每次存檔由讀庫六次、摘要四次，降為兩次與一次；一萬筆在桌面 Chromium 由約 0.40 秒降為 0.27 秒。核對的規則沒有減少。日誌仍寫入前後兩份完整內容，要再少就得改資料格式。

主庫放在 localStorage。2026-12-28 在 GitHub 模擬器實測：Android 16 可放 5,238,784 個 UTF-16 單位；iOS 26.5 算位元組，內容只要有一個中文字就只剩 2,617,344 個，約一萬五千則短記事。用到七成時「資料與備份」會說明，八成時打開 App 會提醒，真的滿了會說清楚是滿了。要突破這個上限，得把主庫移到 IndexedDB，是資料格式變更，須由擁有者決定。

草稿是否已送出，以記事編號判斷，不看時鐘。編號只增不減，手機時間往回調也不影響。
