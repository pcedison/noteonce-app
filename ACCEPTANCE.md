# v1.0.5 驗收追蹤

[回工程進度](STATUS.md) · [固定候選](https://github.com/pcedison/noteonce-app/commit/a1853f9712fe54a22139ca1e130cb3f066219260)

2026-12-19 驗收紀錄，2026-12-20 核對統計，未重新執行。電腦端 26 組通過、13 組受阻（9 組 P0）、1 組未測。通過含固定虛構資料與模擬測試，不代表原生或實機通過。Q30 僅為本機權限模擬。受阻表示缺少完整證據。

## 驗收案例

| 案例 | 等級 | 項目 | 既有結果 |
|---|---|---|---|
| Q01 | P1 | 乾淨首次 | 通過 |
| [Q02 · #1](https://github.com/pcedison/noteonce-app/issues/1) | P0 | 中文輸入 | 受阻 |
| Q03 | P0 | 落地與重試 | 通過 |
| Q04 | P0 | 跨日草稿 | 通過 |
| Q05 | P1 | 週與日 | 通過 |
| Q06 | P1 | 月與年 | 通過 |
| Q07 | P1 | 附近日期 | 通過 |
| Q08 | P1 | 設定與回顧 | 通過 |
| Q09 | P1 | 勾選與印章 | 通過 |
| Q10 | P0 | 文字與日期 | 通過 |
| Q11 | P0 | 跨日整理 | 通過 |
| Q12 | P0 | 批次動作 | 通過 |
| Q13 | P0 | 刪除與復原 | 通過 |
| Q14 | P0 | 重新載入失敗 | 通過 |
| Q15 | P0 | 重複實例 | 通過 |
| [Q16 · #2](https://github.com/pcedison/noteonce-app/issues/2) | P0 | 單筆通知 | 受阻 |
| [Q17 · #3](https://github.com/pcedison/noteonce-app/issues/3) | P0 | 晚間與鎖屏 | 受阻 |
| Q18 | P0 | 備份往返 | 通過 |
| Q19 | P0 | 合併與衝突 | 通過 |
| Q20 | P0 | 失敗原子性 | 通過 |
| [Q21 · #4](https://github.com/pcedison/noteonce-app/issues/4) | P0 | 跨版遷移 | 受阻 |
| [Q22 · #5](https://github.com/pcedison/noteonce-app/issues/5) | P0 | 離線與更新 | 受阻 |
| Q23 | P1 | 本機關鍵字 | 通過 |
| Q24 | P0 | 購買證據 | 通過 |
| Q25 | P0 | 取件時間線 | 通過 |
| Q26 | P0 | 預約 | 通過 |
| Q27 | P0 | 金額 | 通過 |
| Q28 | P0 | 缺證與否定 | 通過 |
| [Q29 · #6](https://github.com/pcedison/noteonce-app/issues/6) | P1 | 語意與降級 | 受阻 |
| Q30 | P0 | 權限邊界 | 通過 |
| [Q31 · #7](https://github.com/pcedison/noteonce-app/issues/7) | P0 | 撤銷與隔離 | 受阻 |
| [Q32 · #8](https://github.com/pcedison/noteonce-app/issues/8) | P0 | 交易 | 受阻 |
| Q33 | P0 | 文字安全與失敗 | 通過 |
| [Q34 · #9](https://github.com/pcedison/noteonce-app/issues/9) | P1 | 60 情境巡覽 | 受阻 |
| [Q35 · #10](https://github.com/pcedison/noteonce-app/issues/10) | P1 | 外觀與可達性 | 受阻 |
| [Q36 · #11](https://github.com/pcedison/noteonce-app/issues/11) | P0 | iOS 候選 | 受阻 |
| [Q37 · #12](https://github.com/pcedison/noteonce-app/issues/12) | P0 | Android 候選 | 受阻 |
| [Q38 · #13](https://github.com/pcedison/noteonce-app/issues/13) | P1 | 系統入口 | 受阻 |
| Q39 | P1 | 大量跨期 | 通過 |
| [Q40 · #14](https://github.com/pcedison/noteonce-app/issues/14) | P1 | 回訪與價值 | 未測 |

## 畫面對照

- 已有對應操作（38） G03、G04、G05、G06、G07、G08、G09、G10、G11、G13、G14、G15、G16、G17、G18、G19、G20、G21、G22、G23、G24、G26、G27、G28、G29、G30、G31、G33、G37、G38、G47、G50、G53、G54、G55、G56、G57、G58
- 部分完成（18） G12、G25、G34、G35、G36、G39、G40、G42、G43、G44、G45、G46、G48、G49、G51、G52、G59、G60
- 無完整流程（4） G01、G02、G32、G41

## 後續更新

每次重測附上案例編號、產品提交、環境、測試結果、證據連結與待辦。變更範圍時保留歷史結果，另記不適用原因。未授權的外部連線與交易維持關閉。
