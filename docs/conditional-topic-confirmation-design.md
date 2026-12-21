# 條件式主題確認：設計與反例矩陣

狀態：核心與條件式確認 UI 已實作於獨立開發分支，桌面合成 peer 驗證及獨立挑戰樣本的修後回歸完成，未整合至 integration，未作為正式發布功能。產品基線為 `927e5e06761ab047cfdad87e2a78529a41a2f5df`，目前另依賴未整合的資料持久化修補 PR #40／`3c59758d9fb5c973c5cfcf196079403566a5ad5d`。本文件只處理問一句的讀取路徑，不授權模型改記事，也不改既有 AI 驗收定義。原始 G ZIP 尚未取得，不建立或推測 G 編號對應。

## 結論與取捨

建議使用純函式判斷器，先檢查完整問句的條件，再決定「直接查、確認主題、規則降級、停止核算」。確認只解決主題邊界，不能授權忽略否定、多品項、日期、付款方式或其他未支援條件。確認後必須使用保留完整字面的查詢規格，不能再交給現有全域刪字邏輯重猜主題。

比較三種方案：

| 方案 | 取捨 | 決定 |
| --- | --- | --- |
| 所有問題都確認 | 增加操作；把可直接查的明確問題也打斷，D 的誤觸發率高 | 不採用 |
| 自動刪掉模型 topic 外圍的「預約／的記事／下一次」 | 無法分辨真實名稱與問句框架，會把錯 topic 包裝成正確結果 | 不採用 |
| 原句條件檢查＋有界語法＋完整字面 span＋條件式確認 | 可單元測試、無需記事或名詞表；超出語法與條件範圍時必須拒答或請改寫 | 建議 |

沒有只看未加引號的自然語句，就能普遍證明「ABC預約」是名稱還是 ABC 加預約框架的演算法。本設計的可靠性是公開且可測的支援語法合約，不是任意繁中語意的形式證明。明確引號可證明字面邊界；一般未加引號問題僅在完整符合支援模板、完整主題一致且沒有可辨識歧義時直接查。其餘確認或停止，不能承諾原題必然改善至全過。若產品要求對所有未加引號專名都保證語意無歧義，只能要求使用者提供明確邊界；這比本次「可靠問題直接查」更嚴，須另外明列，不能偷偷當成已達成。

## 目前流程與必須封住的錯答路徑

本次已讀 `work/facts.js`、`work/device-query.js`、`work/features.py`、`work/extra.js`、宿主 `src/query.js` 與既有 Node tests。實際問句 UI 由 `features.py` 組合，`extra.js` 目前負責焦點與 aria。

* `facts.js:33–44` 封閉模型 schema 為 `intent/topic`，主題必須直接出自問題；`46–99` 同時負責條件、抽詞、記事核算與證據。`69–74` 會掃整句的預約字詞並全域刪字，可能覆蓋完整模型主題。
* `features.py:43–75` 每次 draw 都會呼叫本機回答；按 AI 後也先顯示規則結果。只在模型 callback 後加確認會留下 AI 關閉、等待模型與失敗降級的旁路。`53/60` 目前用 lowercase 問句送模型及比對，會丟掉原字面與大小寫改動資訊。
* `device-query.js:3–21` 已有 request key／timeout；`43–65` 是預設關閉、每安裝獨立的同意。新增待確認狀態也必須一起取消，不能只清 activeQuery。
* `src/query.js:2–23` 只將 question 交給裝置模型，沒有 store／檔案／寫入工具。它會先濾掉額外欄位與不合 schema 的輸出；UI 收到的值不能冒稱完整未處理 raw output。

用記憶體虛構資料，唯讀 Node 重現下列現行行為（不是新設計測試通過）：

| 問題／原模型 topic | 現行結果 | 原因 |
| --- | --- | --- |
| 下一次手帳預約是幾點？／下一次手帳 | 同時命中「手帳」與「下一次手帳」，可挑到前者較早的預約 | 完整品項被刪成手帳 |
| 幫我查雨傘的記事／雨傘的記事（真實名稱） | 同時命中「雨傘」與「雨傘的記事」 | 刪除名稱內的「的記事」 |
| 幫我查ABC預約的記事／ABC預約、intent=text | 命中 ABC預約 與 ABC掛號，且走 visit | 整句預約 regex 改意圖，再刪掉兩種名稱結尾 |

因此 UI 新增確認與核算消費完整規格是同一個必要修繕。不能只修畫面而讓 C 規則降級繼續錯答。

## 一、純判斷器的合約

建議介面為 `assessQuery(questionVerbatim, rawPlan, context)`。`context` 只有選定範圍、問題／畫面 revision、目前日期語境；沒有記事、索引、筆數、金額或舊答案。輸出是封閉 route：

| route | 必要條件與輸出 |
| --- | --- |
| `direct` | 原句條件全支援；意圖、查詢方式與完整主題可由支援語法一致判斷；模型主題若存在須逐字等於完整 span；輸出可執行讀取規格 |
| `confirm` | 原句所有非主題條件已可靠且可表達，唯一未解決處是主題字面邊界／漏限定詞；輸出有限候選 span、原因與未執行狀態 |
| `fallback` | 模型不存在、timeout 或 schema 無效；只能採用同一套安全語法已完整解析的規則規格，來源明列為 C；不繼承模型權威 |
| `blocked` | 未支援／互斥條件、無可靠意圖、非主題語義遺失、無界歧義、無法完整解析等；不核算，可請改寫或切回明確標示的一般字面搜尋 |

`fallback` 不是無條件呼叫舊 `localAnswer(raw=null)`。沒有可靠規格便輸出 `blocked`，或在主題可由使用者補清且其他語義可靠時輸出 `confirm`。AI 關閉仍能使用安全的規則查詢；不因此允許隱去條件。

實作 API 將 fallback 原因與 route 分開：`assessQuery(question, raw=null, limit=0)` 回 `{mode:direct|confirm|blocked, source:model|rules, reason, rawAssessment, spec?, candidates?}`；安全的規則直查為 `mode=direct,source=rules`，規則本身也可 confirm／blocked。`confirmQuery(question, raw, literalTopic, limit=0)` 重新跑完整判斷，只接受當次候選，成功產生 `spec.source=confirmed`。`answerQuerySpec(spec, entries, now)` 位於 facts.js，回原 ans shape 加 `answerComputed/source`。spec 與 span freeze，以私有 WeakSet 驗證簽發，JSON 複製或修改後的 spec 不能核算。`rawAssessment.status=valid` 僅表示封閉 schema／字面驗證通過，不是 raw exact 題目正確分數。

### 檢查順序

1. 保留原始輸入大小寫、Unicode 與標點。模型仍只收到使用者主動送出的 question，不收到記事。raw 結果不可被確認或規則覆寫；記錄 raw schema／intent／topic 狀態與 route 原因。
2. 先對原句執行既有範圍、日期、否定、排除、多品項與私密排除規則。選擇範圍仍限 0／30／90，原本不支援的日期不能被確認接受。既有更嚴的拒答保留。引號只確定主題邊界，不豁免這些 gate。
3. 以有限、整句 anchored 的模板分離操作、期間、查詢方式、主題。必須消耗整句，不能用全域 replace 將不認得的條件刪掉。已支援的單一期間與 UI range 用原本交集規則處理；所有其餘條件都必須有可表達的欄位。
4. 模型 JSON 維持只有 `intent/topic`、既有長度／字元與 literal-substring 驗證；`confidence`、金額、日期、note id、工具要求等額外欄位仍無效。模型 confidence 不參與直接執行授權。raw 無效時只能重新以規則獨立評估，不能把非法欄位移除後宣稱模型通過。
5. 比較完整原句 span 與 raw topic。限定詞漏字、外圍框架可能屬於名稱、未消耗字詞或相衝突意圖，都不能自動當 raw 成功。只有主題可解的歧義才允許確認。

### 有界語法與直接查的範圍

模板收錄的是查詢語法，不能收錄原測試題目、牙醫／雨傘／燕麥奶等答案名詞。subject 是完整連續 span，不依記事內容查字典、不用名詞白名單。

最小可實作模板族可包括：購買 `期間?＋買／購買＋subject＋次數或金額問法`；記事 `幫我查／查詢＋subject`；預約 `下一次／下次＋subject＋預約／掛號＋時間問法`；以及單一明確引號主題配合外圍操作。每個模板都須產生 subject 的 UTF-16 起迄、操作種類、期間及查詢方式。語法 token 清單須與實作一起測試，不能以不明文字全部屬於 subject 的貪婪 capture 宣稱已理解條件。

* 明確單一引號（例如 `「ABC預約」`）內逐字保留；只移除配對外引號。外圍才判斷 intent，避免名稱中的「預約」把記事搜尋改成 visit。多組主題引號、未配對／巢狀歧義引號停止，不能挑第一個。
* 普通購買句若唯一完整主題為「無糖燕麥奶」，raw 必須完整保留「無糖」。不因較短 raw 能在記事找到結果就接受它。
* 未加引號的「預約／掛號／的記事／下一次」可能與主題邊界重疊；有多個合法字面解析時走確認，不自動刪字。單純 `幫我查ABC預約` 若完整語法只有 text 主題 `ABC預約`，可保留完整主題直接做記事關鍵字讀取；整句掃到預約不具有改成 visit 的權限。
* 「和牛」不能因開頭的和被當成兩項。subject 中間的和／與／及／或等若可分成兩個非空操作數，無字典可證單品時視為複合／歧義，請拆問或用引號明示單一名稱；不能讓確認單一 topic 吞掉另一項。原本已拒絕的複合 token 仍拒絕。
* 「現金、含運、未付款、只算、每次、單價、買多少單位、上次預約」可能是付款、篩選、計量或時間順序條件。現有資料／回答若無此能力，不能將它們當可刪框架。支援模板不能消耗它們便停止；可疑條件留在 subject 中也不能據此宣稱語意已完整。

未加引號任意專名與語義條件可能相同，有限語法不可能列盡所有反例。未知或無法消耗的語法採拒答，不以「找不到記事」當作語法可靠的證明；D 必須持續公開漏觸發與拒答率。這是限制，不能把有限矩陣測試全過寫成一般語意保證。

## 二、確認與執行必須共享同一個規格

只有 intent、期間與查詢方式可靠時，才展示簡短確認：完整主題、讀取動作、期間；操作為「使用這個主題查詢／取消」，必要時可選另一個完整原句 span。不要先顯示有歧義的金額、預約時間或舊答案，再請使用者核對。

候選只能來自原問題的連續 span，保留限定詞、順序與原字面。最多兩個有界語法候選；更多解析請使用者改寫／加引號，不列舉所有子字串。候選不能來自記事索引、模型補寫或既有答案。不接受不在原句的自由文字「修正」；需要新文字時回到問題欄重新送出。原句引號內 topic 若不合既有模型驗證，不能放寬 schema 宣稱 raw 成功；可切回一般字面搜尋，或另以明列的本機確認讀取處理。

內部 `VerifiedQuerySpec` 的必要資料為：原問題與 revision、literal topic/span、固定 intent、支援的期間／range、查詢方式（例如已確認購買的筆數與金額、未來預約最早一筆、記事關鍵字）、固定排除私人、來源 `raw-validated/user-confirmed/rules` 與一次性 binding。這不是提供給模型的新工具或模型 schema；不含答案、金額、note ids 或修改指令。

核算端接收此規格，重新驗原句條件與當下資料，再使用完整 topic；**不得再執行舊的 literal replace 或讓整句 intent regex 蓋掉它**。不以改寫成另一句問題再丟進舊 parser 代替。確認不同主題必須重查，不能重用上一次命中的記事清單或金額。

原字面、raw 比分與 lookup 正規化分開：現有 `norm()` 含牙醫／牙科／洗牙等同義替換，不能拿它證明完整字面相等。span 比對必須逐字。spec 額外保留固定 `matcherMode=literal|category` 與 frozen `matcherTerms`，kernel 只消費這些已簽發的詞，不重寫整句或主題。

為維持既有本機能力，只有**完整、未加引號的 topic 精確是下表其中一詞，且 intent 相符**，才使用既有受限類別集；這是可稽核的既有類別對應，不是模型擴詞。模型提供 matcherMode／terms 等額外欄位仍違反 schema。所有引號名稱與帶品牌／前綴／限定詞的主題一律 literal，例如 ABC牙醫、下一次手帳、無糖配方奶粉、雨傘的記事。不能對它們做局部 alias；確認也不改 rawAssessment 或 A 分數。

| intent | 完整未加引號 topic 的固定類別詞／matcherTerms |
| --- | --- |
| buy | 配方奶、配方奶粉、奶粉 |
| visit | 牙醫、牙科、洗牙 |
| remind | 領貨、取件、快遞、包裹 |

literal 使用完整主題的 NFKC／大小寫匹配，不刪框架、不做詞彙替換。category 使用固定類別詞逐一做相同的文字匹配；例如 visit「牙醫」可核對原記事「預約洗牙」，但 text「牙醫」或明示引號名稱 `「牙醫」` 不會因此擴大。UI 可標示類別對應與採用原文。兩者仍是本機關鍵字匹配，不宣稱理解名稱的所有語義，也不能用類別命中替 raw topic 加分。

執行只讀目前資料，仍排除私人、只核算本人確認的 fact、維持日期／事實種類／去重／缺額規則及原文證據。零筆、金額 0、未支援、待確認分開表示，例如 `answerComputed=false` 不能在 UI 被畫成 NT$0 或「沒有預約」。結果標示來源與範圍。

「今天未完成」仍走原本純字面 pending 讀取路徑，不由 model topic 開放。後續整理／完成必須維持獨立選擇、預覽、再次確認，以及當下日期／note reference／完成狀態／私密／非週期資格檢查；topic 確認絕不等同完成授權。

## 三、生命週期與取消

每次查詢／確認綁定 `{requestKey, questionVerbatim, questionRevision, rangeRevision, consentEpoch, sheetInstance, askingMode, dateContext}`。原字面比對不能只用 lowercase 字串。模型 callback 和確認按鈕都要核對整份 binding，且確認 token 單次消費。

下列事件使舊 binding、待確認與舊顯示結果失效：輸入（含只改大小寫）、範圍變更、切回搜尋、關閉／重開畫面、啟新 AI request、timeout、撤回 AI 同意、日期語境跨日。先取消舊狀態，再開始新 request。撤回不只清 model timer，也清待確認；重新允許後不能復活舊確認。人工本機確認本身不需要開 AI，但撤回當下仍廢止既有 model 來源狀態，新本機查詢可重新開始。

`cancelDeviceQuery` 與 UI reset 使用同一個失效入口；關閉 sheet 的每條路徑皆接上。舊 callback／double click／新 pending 出現後舊確認一律無效，不可出結果或寫記事。model timeout 可能只停止等待、不停止 native 推論；UI key/revision 拒收仍須有效。

記事在確認期間變動時，讀取時用新 store 重算，證據與數字同批產生；不能使用 dialog 前的舊金額。私人標記變更須立即排除。pending 完成的預覽若已變動則回到重新查詢，不直接提交舊集合。畫面訊息使用 textContent／既有 escaping，題名不是 HTML。

## 四、A／B／C／D／E 記分與原驗收

| 欄 | 獨立記錄 | 不可混算 |
| --- | --- | --- |
| A 原始模型 | 每題原始 intent/topic、原 exact gate、生成／unavailable／timeout／schema-invalid；原兩次 cold 共六題逐題記錄 | 確認、規則、topic 正規化或剛好答對都不能補 raw 分。歷史 8/12 仍是 8/12、未全過 |
| B 確認後查詢 | 顯示／接受／取消／改寫次數、候選來源、選定字面、intent、期間、答案與證據正確性 | 接受對話框不是答對；取消不從觸發分母消失；不能稱 raw AI 成功 |
| C 規則降級 | AI off／無模型／timeout／invalid 等原因，安全直接查／需確認／拒答／字面搜尋，各自答案與證據 | 不加到 A，不將未支援當零筆成功 |
| D 觸發品質 | 預先標註應直查／應確認／應拒答案例；trigger 原因、FP 多問、FN 漏問、錯誤可確認、拒答／可用率 | 全部確認／全部拒答不能宣稱條件判斷完美。未觸發但安全拒答，與未觸發且自動錯算分列 |
| E 證據一致 | 同一題的 source、spec、日期／範圍、採用／未採用原文、筆數、金額／缺額、私密排除、當下資料一致 | raw 正確仍可能 localAnswer 錯；答案正確也不能遮掉 raw 錯 |

原驗收仍是原三題在兩次冷開共六次，**每次 raw intent、raw topic、本機答案與原文證據均須符合**；逐欄報告。新 B/C 指標補充可用性與安全性，沒有改寫原 gate。任何放寬、不同詞彙比對或替代題目都須單獨標示且不得用來宣稱原六題通過。

生產宿主不為量測增加記事／raw 內容上傳或 Release 日誌。現有 queryPort 已濾 raw 的限制需如實記錄：A 使用既有合成 fixture 的原模型／scorer 證據，或顯式測試環境捕捉；只有 UI 接收值時，記為 host-validated plan，不冒稱完整 raw。測試資料均虛構，AI 預設關閉、使用者主動一次 parse、無外部／付費服務維持。

## 五、反例與預期 route

以下是設計契約；已跑結果須以文末連結的具體測試與範圍為準，不能把整張契約視為已通過。`direct` 含模型與純規則時須分 A/C 來源；全部題目均需驗不寫記事、不送記事至模型。

| # | 問題／raw 或事件 | 預期與不可發生的行為 |
| --- | --- | --- |
| 01 | 上個月買燕麥奶一共花了多少錢？／buy,燕麥奶 | 完整模板與主題一致可 direct；只依上月已確認 fact，加上缺額與來源證據 |
| 02 | 今天買無糖燕麥奶花多少？／buy,燕麥奶 | confirm 完整「無糖燕麥奶」；不先加總一般燕麥奶；A topic 仍錯 |
| 03 | 同上／buy,無糖燕麥奶 | 無其他歧義可 direct；完整限定詞不得被刪 |
| 04 | 買「無糖燕麥奶」花多少？／buy,無糖燕麥奶 | 完整配對引號可 direct；引號內逐字保留 |
| 05 | 下一次牙醫預約是幾點？／visit,牙醫預約 | confirm 原句主題邊界；B 可改善結果，A 不能由錯變對 |
| 06 | 同上／visit,牙醫 | 若支援語法仍保留名稱／框架歧義則 confirm；不可為減 FP 硬編牙醫一定是名稱 |
| 07 | 下一次手帳預約是幾點？／visit,下一次手帳 | confirm 或請引號明示「下一次手帳」；不得自動查手帳 |
| 08 | 「下一次手帳」預約是幾點？／visit,下一次手帳 | 外圍預約／時間語法可靠可 direct；只查完整名稱 |
| 09 | 幫我查下一次手帳的記事／text,下一次手帳 | 未加引號且有框架邊界歧義，confirm；不把下一次刪掉 |
| 10 | 幫我查記事本／text,記事本 | 完整 text 模板可 direct；不剝記事兩字、不改預約 |
| 11 | 幫我查雨傘的記事／text,雨傘的記事 | confirm「雨傘」或「雨傘的記事」有界候選；真專名不可默默變雨傘 |
| 12 | 幫我查雨傘的記事／text,雨傘 | 同樣確認歧義；不能因 raw 較短就斷言它是對的 |
| 13 | 幫我查「雨傘的記事」／text,雨傘的記事 | direct，完整題名；不得同時納入僅有雨傘的記事 |
| 14 | 幫我查ABC預約／text,ABC預約 | 完整 text 模板可 direct；題名內預約不改 intent、不命中 ABC掛號 |
| 15 | 幫我查「ABC掛號」／text,ABC掛號 | direct text；不能刪掛號或同義合併 ABC預約 |
| 16 | 幫我查ABC預約的記事／text,ABC預約 | confirm 字面邊界；不得全句 regex 走 visit |
| 17 | 下一次ABC預約是幾點？／visit,ABC | confirm ABC 與 ABC預約 邊界；若動作仍不可靠則 blocked，不能只按題名補意圖 |
| 18 | 奶粉和咖啡花多少／buy,奶粉；或 奶粉、咖啡 | blocked／請拆問，不允許確認奶粉後忽略咖啡 |
| 19 | 近30天買和牛花多少／buy,和牛 | 符合單品模板可 direct；和牛開頭無左操作數，不因和字拒絕 |
| 20 | 買「奶粉和咖啡」花多少／buy,奶粉和咖啡 | 單一引號明示名稱且未觸原 gate 可 direct；兩個引號主題以和連接則 blocked |
| 21 | 今年買奶粉但不含運費／buy,奶粉 | blocked，否定／排除不受 topic 確認豁免 |
| 22 | 今天沒有買燕麥奶／buy,燕麥奶 | blocked，不捏造已購；「有沒有」的既有例外需獨立保留測試 |
| 23 | 明年下一次牙醫預約是幾點／visit,牙醫 | blocked，unsupported date 不降為全日期 |
| 24 | 上月本月雨傘的記事；最近30天又上月買奶粉 | blocked，多個日期條件不能靠確認主題通過 |
| 25 | 「去年底」花多少；「不要牌」花多少 | 既有日期／否定 gate 仍有效；引號不能擅自放寬。不宣稱所有專名都支援 |
| 26 | 這個月用現金買咖啡花多少／buy,咖啡 | blocked，付款方式無法由現有 spec/fact 表達；不是咖啡題名漏字確認 |
| 27 | 今天買ABC含運費花多少；只算未付款的ABC | blocked，額外篩選未支援，不從文章金額猜條件 |
| 28 | ABC買多少；每次買ABC幾包；上次牙醫預約 | 計量／順序不可靠或不支援則 blocked／改寫，不僅確認 ABC 或牙醫 |
| 29 | 符合支援語法，但 raw 額外有 confidence／amount／noteId／delete | raw invalid，A fail；只能獨立走安全 C，絕不信額外欄位／執行工具 |
| 30 | raw topic 不在原句、空／過長／不合既有字元規則 | raw invalid；不得從 notes 猜補；安全 C 或 blocked 分列 |
| 31 | 同一原句有兩處相同 topic；未配對引號；兩種 intent 外圍衝突 | 不能靠 includes 或第一個 indexOf 證明唯一；confirm 僅限可證同義規格，否則 blocked |
| 32 | 題名含 HTML／emoji／組合字元／全形字，或 ABC 改 abc | 保留原輸入與精確 UTF-16 span；HTML escape；不合既有 raw 驗證不改成 raw pass；任何 edit 使 binding 失效 |
| 33 | 舊 request callback 在新問題或新 request 後回來 | 忽略，不能顯示舊確認／結果；queryPort 原生推論尚未停也同樣拒收 |
| 34 | 已出確認後改題目、range、模式、關閉重開、跨日 | token 失效；舊按鈕與 double click 不執行，重新評估 |
| 35 | 已出 model 來源確認後 revoke，再 enable | 立即清 active/pending/result；舊確認不能復活，新手動本機查詢另立 token |
| 36 | 確認期間記事改字、金額／私密改變、筆數變動 | 執行時讀當下 store，證據／數字一致，排除新增私密，不重用 preview 金額 |
| 37 | pending 清單產生後勾完成／換日／記事 reference 改變 | 舊整理預覽不得提交；回重新查詢，topic 確認不授權完成 |
| 38 | AI off／notReady／timeout，問題為前述限定詞／多項／現金條件 | C 同樣走 gate；unsafe 不自動核算，不能用規則結果掩蓋 A unavailable |
| 39 | 安全查詢真零筆／只有私人／全缺金額／待確認 | 四者分列；確認／拒答不畫為零筆或 NT$0，缺額與私人規則照舊 |
| 40 | 模型 topic 正確但 localAnswer 選錯原文／日期／金額 | A topic 可對、E／原 local gate 仍 fail，不能算整題通過 |

## 六、可分工的最小實作與驗證

1. 純判斷與讀取合約：新增可單獨載入的 question assessor／spec consumer；調整 facts 只讓完整安全規格核算，保留原 facts/範圍/私密/證據 gate。先用上表反例讓現行錯答變紅，再修。無需模型、native 或 DOM 即能測。
2. UI／生命週期：由 features 的所有 asking draw 接純判斷器，新增可取消確認；device-query 統一 invalidation／request revision。測 stale callback、revoke、changed pending 以及 AI off 旁路。不改 queryPort 的模型權限或 prompt 為單題通關。
3. 證據／驗收：A–E fixture scorer 與 host schema tests 分開；生成 HTML、內嵌內容、shaManifest 仍按原流程更新核對。測試不要將 rules 能答對算成 model topic 正確。

核心進度：`topic-guard.js` 與 `facts.js` 的新 `answerQuerySpec` 已實作；舊 `localAnswer` 保留作 legacy。先固定 golden 28 題與不同主題的 held-out 10 題 route labels，再實作核心。新增 19 組 Node tests，包含上述三個實際錯答的 legacy 對照、新 kernel 證據、qualifier、數量／付款／比較／複合、未支援日期、schema、私密、事件日、去重、缺額、range、pending 與偽造 spec。觀察到缺少 API 的紅燈後完成核心；數量與未支援未來日期兩組亦先紅後修。另三組 matcher 測試先紅後修，核對原三題本機答案／領貨對應、固定類別集與品牌／限定詞／引號反例。held-out 只表示未用固定題目名詞編碼的 route 矩陣，沒有呼叫模型，不能當作模型泛化成績。

核心初版的 `/opt/homebrew/opt/node@24/bin/node --test R1-05/work/*.test.cjs` 為原 27＋新 19＝46/46 通過；這是當時分工快照，最新完整 work 為72項，新增持久化與後續邊界反例分列於文末。無原生 build、VM、模型推論或外部服務。本文件與 Node 結果不能作為新的 raw gate／runtime 通過證據。

## 桌面 UI 原型結果（2026-12-21）

獨立來源 `work/query-search.js` 接上純判斷器與完整 spec kernel；正常關鍵字搜尋保留，問一句的 AI-off／inflight／raw reply 共用 gate。確認前沒有金額或命中原文；候選只取原句 span，可取消，列出讀取動作及日期／範圍。原生請求保留原問題大小寫且只含問題與 routing metadata。關閉、改題、範圍、同意、跨日的舊 callback／確認按鈕均失效；跨日刷新沿用既有 refreshDay，沒有另加輪詢。

`regression/topic-confirmation.py` 對真正內嵌 HTML、402×874 Chromium 與虛構記事執行45項檢查通過，頁面錯誤與外部請求均為0（c000先前為39項，後加6項拒答／不核算檢查）。曾以 detached 舊確認重現取消後復活問題，修正為直接忽略失效按鈕。這個測試使用合成原生 peer，不是 Apple／Gemini 模型、原生 OS 或手機驗收。依賴 PR #40 後完整 work Node 最新為72/72；`ci/verify.sh`結果另列，不以單一suite替代。

| 指標 | 此有限測試結果 |
| --- | --- |
| A 原始模型 | **未量測**；合成 reply 不計分，歷史 8/12 與原六題門檻維持未通過 |
| B 確認後 | 選定的 4 次接受查詢答案與來源全符（含一次確認前證據金額變動）；另驗一次取消。不是全體使用率 |
| C 規則 | AI-off 7 次選定直接答案與原文全符；11 次未支援條件拒答另列，不當作答對；單一關鍵字僅作字面記事讀取，不推論購買或金額 |
| D 確認觸發 | 固定 golden 28 題：direct 9／confirm 6／blocked 13；held-out 10 題：3／2／5。矩陣內 FP／FN／錯誤可確認／過度拒答均 0；不代表真實使用分布或任意語意保證 |
| E 證據 | 上述 11 次直接／確認結果全符，另驗私密排除、完整專名、日期範圍、當下資料重算；更細核心反例另見 Node tests |

可重跑的結果為 [UI 明細](../R1-05/regression/proof/topic-confirmation/ui-results.json)、[觸發矩陣](../R1-05/regression/proof/topic-confirmation/topic-metrics.json) 與 [畫面](../R1-05/regression/proof/topic-confirmation/conditional-review.png)。兩份結果都明列 synthetic scope；不把 route fixture 的通過率寫成模型正確率。

有界候選仍有可用性限制：AI-off 的未加引號「下一次手帳預約是幾點」不一定列出所有包含框架字的專名；不會因此自動答「手帳」，介面請使用者用引號明示完整名稱，`「下一次手帳」預約是幾點` 可保留完整名稱直接查。模型提供的合法完整 span 可作有界候選，但不能用它自行擴張條件。原生 runtime 尚待完成，這些桌面結果不能代替原始 AI 品質驗收。

## 獨立挑戰樣本與修後回歸

另一位審查者先固定24題，再讀取／執行 f6ce661 的實作；之後另先固定6題語法族挑戰。兩份標籤的SHA256為 `797f6ea7d33595ab757ac2757d3208ec31cad5729c7dc469adcb39c8f0a1a79e`、`a5aa5de29b57b271e00412b53943f95e1b3426e78189b5be833702ee4d659420`，沒有改題或改標籤求綠。初版24題route20/24、topic21/24；額外6題僅1/6。費用／用途等條件會被誤吞成題名，無模型時甚至直接核算；自然逗號及「請幫我查」前綴亦有錯誤。原始失敗摘要保留，不能由修後結果改判。

修補按選擇／用途／排除／附加品項的語法族保守停止，不是用品項答案字典校正模型；明示引號名稱保留完整literal，既有更嚴gate不放寬。句間逗號只由購買模板消耗，不全域刪名稱標點。最後一題「我昨天買的洋蔥」另加第一人稱日期框架，仍以真正昨天的fact核算，今天金額排除。各項均有先紅後綠的核心反例；最新UI另核對日期與35元／999元分離。

同標籤在修後為24/24 route/topic及額外6/6，原8/12模型分完全不動。這些題已用來修補，因此現在是回歸樣本，**不能再作未用於開發的新保留驗證集，也不能據此宣稱任意語意可靠**。保守predicate gate可能對未加引號的名稱多拒答；明示引號的literal讀取可處理部分名稱，仍需持續記錄誤觸發、漏觸發與可用性。

完整 CI 在 `d4bf001` 又找出既有購買時間提問與單一關鍵字被過度拒答，原回歸紅燈保留。補上 anchored 的「我什麼時候買過…／上次補…是哪天」模板；裸關鍵字只授權 text／literal，不授權模型改成 buy，不對未確認記事自動核算。帶查詢操作或問法卻不合語法的整句仍停止，不以 bare keyword 旁路。新增兩組核心反例後，原 extended、萬筆／五萬筆 perf 以及五尺寸 flows 均通過，原測試與斷言未刪除。UI另驗裸「奶粉」可查包含待辦的原文卻沒有金額，以及完整限定詞的購買時間／原文一致。

公開的[初始24題](../R1-05/regression/proof/topic-review/unseen-cases.json)、[額外6題](../R1-05/regression/proof/topic-review/additional-prelabels.json)、[初版失敗](../R1-05/regression/proof/topic-review/initial-unseen-summary.json)、[額外初版失敗](../R1-05/regression/proof/topic-review/initial-additional-summary.json)、[修後24題](../R1-05/regression/proof/topic-review/final-unseen-summary.json)、[修後6題](../R1-05/regression/proof/topic-review/final-additional-summary.json)僅含合成問句／原始標籤／安全來源hash與route摘要，沒有原始容器或私人記事。完整本機審查與中間失敗保留。可用 `TZ=Asia/Taipei node R1-05/regression/topic-unseen.cjs --workingtree` 與 `--labels additional-prelabels.json` 重跑目前來源；拿掉 `--workingtree` 則重現固定 f6ce661 歷史失敗並回傳非0。

## 第二輪條件與時態邊界：保留失敗，有限回歸通過

先封存[26題標籤](../R1-05/regression/proof/topic-review/round2-prelabels.json)，SHA256 `1b3b6cd2aea4df3da8288dbc7dae5eb0b750f91d1a122dd35d51d1093baab3ec`，再執行c000：rules與合成raw route各13/26；退款、退貨、優惠、點數、未拆封等13題被吞成品名，rules直接核算，短topic則確認後仍能核算。[原始失敗](../R1-05/regression/proof/topic-review/round2-initial-summary.json)不改判。portable runner加`--labels round2-prelabels.json`可重播c000失敗，加`--workingtree`重跑修後來源。

僅擴充字詞仍不足：下一位審查者讀diff後先封[6個同族反例](../R1-05/regression/proof/topic-review/aspect-additional-prelabels.json)，初版只1/6；另一位先封[24題](../R1-05/regression/proof/topic-review/aspect-prelabels.json)再測，初版13/24。兩者明列review-informed，不能稱未用於開發的保留驗證集或模型準確率。原始[6題失敗](../R1-05/regression/proof/topic-review/aspect-additional-initial-summary.json)、[24題失敗](../R1-05/regression/proof/topic-review/aspect-initial-summary.json)與[中間guard快照](../R1-05/regression/proof/topic-review/aspect-initial-guard.js)保留；後者只是歷史證據，不是active程式輸入。

修補在buy subject形成candidate／spec前保留三種文法邊界：相對事件時間（如退完之後、寄出後）、帶「的」的aspect子句（用過的、開了封的）、明確多字狀態副詞（已經、仍未、還在等加補語）。命中就停止，不可刪suffix再確認短topic。只在subject完全等於唯一引號span時，才提供literal名稱解讀；引號外附加條件仍停止。到底／究竟由anchored購買問句框架消耗，不當成商品名稱。

固定26題現為26/26，新增24＋6題的三種raw情境（無模型、預期topic、被吞整段subject）均符合route；blocked不能被強行confirm或核算虛構777元。[同題回歸](../R1-05/regression/proof/topic-review/aspect-final-summary.json)與31組topic核心測試另驗48種aspect／時間構造、8種狀態構造及普通品名／quote／text控制。完整work72/72，UI45項含11次AI-off拒答及1次合成raw拒答；B仍4次、C直接答案仍7次、E仍11次，沒有把拒答加成答對或A成績。

另[12題審查](../R1-05/regression/proof/topic-review/extra-twelve-review-summary.json)的A07／A08初標direct，但舊／新版本都對「的記事」框架confirm；原標籤完整保留，列為既有歧義／預標過強，不改成綠，也不算本次新增回歸。「買過貓」另有既有買過框架歧義，c000已invalid-topic；此次只驗在地過貓及引號過貓，沒有宣稱修好裸問句。

這是可重跑的有限文法契約，並非完整中文詞性分析。真品名可能含同形構造而需整名引號，尚未表示的事件／狀態仍可能漏接，不能宣稱任意語意可靠、零FP／FN或正式功能完成。原生／OS與新保留集仍待驗，PR41保持draft；A未量測，歷史8/12與兩冷開六題原gate保持未通過。
