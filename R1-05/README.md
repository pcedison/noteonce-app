# noteonce 極簡記事 R1-05 · 1.0.5

錄製短片時請下載 [離線展示頁](index.html)，在新的瀏覽器設定檔開啟，僅輸入虛構記事。GitHub 檔案頁只顯示原始碼。這是網頁預覽，尚未完成雙平台實機驗收。

[Expo 專案](NoteOnce-Expo-R105/) 內含手機容器、測試及啟動說明。展示頁與 source/trial.html 完全相同。

## 重建與核對

在本目錄執行以下命令，須有 Python 3 與 Node.js。

```sh
mkdir -p out work/r105/candidate
(cd work && python3 build.py)
cmp index.html out/NoteOnce-R1-05.html
(cd NoteOnce-Expo-R105 && node source/generate.cjs --check)
```

## 回退

推送前基準為 rollback/pre-r1-05，提交 e7636794e3628426bd29bf8f4221084f99de5ef5。要撤回新增檔案，可從候選分支另開分支，用 git revert 撤銷加入 R1-05 的提交。無須變動 main 或清除裝置資料。
