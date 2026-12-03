# 中二節奏查分器（CHUNITHM 國際版）

計算機程式期末專題。用 Python + Streamlit 做的網頁查分器：匯入 CHUNITHM-NET 成績後，
計算 Rating（B30 + N20），並提供目標分數計算、推分建議、Rating 歷史走勢。

## 怎麼執行

1. 確認電腦有 Python（在終端機打 `py --version`）。
2. 雙擊 `run.bat`。第一次會自動安裝套件，之後瀏覽器會自動打開查分器。
   - 也可以手動執行：`py -m pip install -r requirements.txt`，再 `py -m streamlit run app.py`
3. 左邊選「範例資料」可以先看看；要看自己的成績，請照「📥 匯入說明」頁的步驟用書籤匯出。

想放上網路讓大家用網址打開（Streamlit Community Cloud），照 [DEPLOY.md](DEPLOY.md) 的步驟做。

如果套件安裝失敗（Python 版本太新），可以先執行 `py install 3.13`，再把 run.bat 裡的 `py` 改成 `py -V:3.13`。

## 檔案說明（報告時可以照這個講）

| 檔案 | 內容 | 對應講義 |
|---|---|---|
| `models.py` | `Chart`、`Score`、`ConstantTable`、`Player` 四個類別；定數表用字典查詢 O(1)，歌名被截斷時用二分搜尋找開頭相同的歌 | 第 2 章 物件導向、第 8 章 搜尋 |
| `rating.py` | 單曲 Rating 公式、評價判斷；用二分搜尋反推「要打幾分」 | 第 8 章 搜尋 |
| `algorithms.py` | 自己寫的合併排序（挑 B30、排推分建議）、二分搜尋（歌名開頭比對） | 第 4 章 遞迴、第 8 章 排序與搜尋 |
| `analysis.py` | 目標分數、推分建議 | 第 3 章 演算法分析 |
| `storage.py` | 讀寫資料檔、產生書籤連結 | 第 3 章 模組 |
| `app.py` | 網頁介面（6 個分頁） | 第 9 章 GUI、事件驅動 |
| `bookmarklet/chuni_export.js` | 在 CHUNITHM-NET 上抓成績的書籤（唯一一段 JavaScript） | — |
| `updater.py` | 「更新歌曲資料」按鈕：下載最新定數表和版本資料，檢查沒問題才覆蓋 | 第 3 章 模組 |
| `tools/build_constants.py` | 終端機版的更新工具（也可以從定數表網頁解析） | — |
| `tools/build_song_info.py` | 只更新版本資料 `data/song_info.json` | — |
| `tools/prepare_upload.py` | 整理出要上傳到 GitHub 的檔案（不含個人資料），見 DEPLOY.md | — |
| `tests/test_rating.py` | 用真實截圖驗證公式：50 個譜面算出 16.7696，跟遊戲一致 | 講義第 1 章「用小例子檢查結果」 |

## 資料

- `data/constants.json`：定數表（Mate，6,958 個譜面），來源：chunisupport（[Qman11010101/constant-table](https://github.com/Qman11010101/constant-table) 的定數表網頁也是用這份產生的）
- 在自己電腦跑時只讀本機檔案、不會上網；要更新資料，到「設定」頁按「🔄 更新歌曲資料」，或執行 `py tools/build_constants.py`
- 雲端版（Streamlit Cloud）每天自動同步一次：有人打開網頁、資料超過一天沒更新時，自動下載最新的
- `data/song_info.json`：每首歌的版本與國際版收錄狀況，來源：[zvuc/otoge-db](https://github.com/zvuc/otoge-db)
- 新曲（N20）判斷：預設是「設定」頁選的目前版本（Mate）加入的歌；`data/new_songs.txt` 有填的話以它為準
- 國際版歌單：優先用書籤從官網抓到的歌單；沒有時用 otoge-db 的紀錄（otoge-db 的國際版資料可能比實際慢）
- `data/sample_*`：範例資料，取自一位玩家 2026/10/19 的截圖（X-VERSE-X 版本，玩家名稱已匿名）

## Rating 規則（VERSE 之後）

總 Rating = (舊曲最佳 30 個譜面 + 新曲最佳 20 個譜面) ÷ 50

| 分數 | 單曲 Rating |
|---|---|
| 1,009,000 以上 (SSS+) | 定數 + 2.15 |
| 1,007,500 ~ (SSS) | 定數 + 2.00，每 100 分 +0.01 |
| 1,005,000 ~ (SS+) | 定數 + 1.50，每 50 分 +0.01 |
| 1,000,000 ~ (SS) | 定數 + 1.00，每 100 分 +0.01 |
| 990,000 ~ (S+) | 定數 + 0.60，每 250 分 +0.01 |
| 975,000 ~ (S) | 定數 + 0.00，每 250 分 +0.01 |

## 測試

```
py tests/test_rating.py
```
