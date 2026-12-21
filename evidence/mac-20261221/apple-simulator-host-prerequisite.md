# Apple 原生推論：宿主前提與1026分開記錄

Apple的WWDC25示範明確說明：在iPhone／visionPro Simulator使用Foundation Models時，開發Mac需有可用且已啟用、準備完成的Apple Intelligence。這是宿主前提，不能只看Simulator內的available。[Apple官方逐字稿](https://developer.apple.com/videos/play/wwdc2025/259/)

PR36／d3a0d90的同一次CI已得到兩層不同結果：Simulator SDK/runtime26.5相符、兩cold皆available／繁中true，但六次生成失敗，安全鏈皆為GenerationError -1→同domain -1→ModelManagerError1026；host plain／typed兩程序卻均deviceNotEligible，guard停止、0次生成。[同次安全回條](apple-ci-50715998548.md)

因此這個CI宿主沒有滿足官方列出的Simulator模型前提，無法用來完成健康的AI推論驗收。這不證明1026的正式含義、唯一根因或舊#30／#31的相同因果；原六次App生成失敗不改成通過／跳過，host的0次嘗試也不改成0/4失敗。

Mac本機已觀察到12次生成成功、無NSError，原始intent12/12、topic8/12仍未達標，不能由環境差異或新主題確認機制抵銷。後續語意修繕須在真正eligible且ready的既有本機環境量測；CI環境缺口另保留。沒有繞過availability、改OS設定、下載替身模型、接外部／PCC或新增付費服務，原兩cold六題raw／答案／原文gate不變。

另只讀既有completed job的setup，可明確取得runner image宣告`macos-26-arm64`與公開revision `20261215.0569`；沒有獨立host uname／architecture測量欄，仍記unknown，不從Simulator ARCHS或image名稱推定實際硬體／Neural Engine，也不推論deviceNotEligible或1026的唯一原因。[必要欄位與來源hash](apple-ci-d3-host-platform.json)
