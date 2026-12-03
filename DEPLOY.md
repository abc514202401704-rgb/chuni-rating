# 把查分器放上網路（Streamlit Community Cloud）

做完之後會有一個網址（例如 `https://chuni-rating.streamlit.app`），任何人用電腦或手機都能打開，不用裝 Python。
全部免費，大約 15～20 分鐘。只要做一次，之後改程式只要重新上傳檔案。

## 雲端版和自己電腦跑的差別

| | 自己電腦（run.bat） | 雲端版 |
|---|---|---|
| 上傳的成績 | 存在 `data/`，下次打開還在 | 只在自己的瀏覽器分頁裡，別人看不到；關掉網頁就清除 |
| Rating 歷史走勢 | 自動保存 | 要自己按「💾 下載歷史紀錄」，下次先上傳回來 |
| 設定、新曲清單 | 存檔 | 只對自己這個分頁有效 |
| 歌曲資料（定數表、版本） | 按「更新歌曲資料」才會更新 | **每天自動同步一次**（有人打開網頁、資料超過一天時自動下載，約 10 秒）；也可以按按鈕立刻更新 |

程式會自己判斷是不是在雲端（看檔案是不是放在 `/mount/src/`），不用改任何設定。
想在自己電腦試試雲端模式：在終端機先執行 `$env:CHUNI_CLOUD="1"`，再 `py -m streamlit run app.py`。

## 步驟 1：整理要上傳的檔案

在 `D:\chuni_rating` 打開終端機，執行：

```
py tools/prepare_upload.py
```

會產生 `github_upload` 資料夾，裡面只有查分器需要的檔案，**不會包含你自己的成績和歷史紀錄**。

## 步驟 2：註冊 GitHub，建立專案

1. 到 <https://github.com> 註冊帳號（已經有就登入）。
2. 右上角「+」→ **New repository**。
3. Repository name 填 `chuni-rating`（英文、不能有空白）。
4. 選 **Public**，其他都不用勾，按 **Create repository**。

## 步驟 3：上傳檔案

1. 在剛建好的專案頁面，點 **uploading an existing file** 這個連結。
2. 打開 `github_upload` 資料夾，**全選裡面的東西**（Ctrl + A），整批拖進網頁。
   - 拖的是資料夾「裡面」的東西，不是 `github_upload` 資料夾本身。
3. 等檔案列表都出現（約 25 個），下面按 **Commit changes**。
4. 回到專案首頁，確認看得到 `app.py`、`requirements.txt`、`data` 資料夾。

## 步驟 4：部署到 Streamlit Community Cloud

1. 到 <https://share.streamlit.io>，按 **Continue with GitHub** 登入，允許它讀取你的 GitHub。
2. 按 **Create app** → **Deploy a public app from GitHub**（或「Yup, I have an app」）。
3. 填寫：
   - Repository：`你的帳號/chuni-rating`
   - Branch：`main`
   - Main file path：`app.py`
   - App URL：可以自己取，例如 `chuni-rating`
4. 打開 **Advanced settings**，Python version 選 **3.12**（或更新的版本），按 Save。
5. 按 **Deploy**。第一次要裝套件，大約 2～5 分鐘，之後就會出現查分器。

## 之後要改程式怎麼辦

1. 在自己電腦改好、測試好。
2. 再跑一次 `py tools/prepare_upload.py`。
3. 到 GitHub 專案頁面 → **Add file** → **Upload files**，把 `github_upload` 裡的東西再拖一次（同名檔案會被覆蓋），按 Commit。
4. Streamlit Cloud 會在一分鐘內自動更新網站。

## 注意事項

- **demo 時建議兩個都準備**：主要用自己電腦跑（不怕網路問題），雲端版拿來給大家掃 QR code 試用。
- 雲端版**一段時間沒人用會進入睡眠**，打開時會看到「Yes, get this app back up!」，按下去等 30 秒～1 分鐘。報告前記得先打開一次。
- 專案是 Public，任何人都看得到程式碼和 `data/sample_*` 範例資料（玩家名稱已改成「範例玩家」）。
- 網站錯誤訊息：在 share.streamlit.io 的 app 右下角 **Manage app** 可以看到記錄（log）。
