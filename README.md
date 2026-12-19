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
| `models.py` | `Chart`、`Score`、`ConstantTable`、`Player` 四個類別；定數表用字典查詢 O(1)；B30／N20 用最小堆積取前 k 名；歌名被截斷時用二分搜尋找開頭相同的歌 | 第 2 章 物件導向、第 8 章 搜尋 |
| `rating.py` | 單曲 Rating 公式、評價判斷；用二分搜尋反推「要打幾分」 | 第 8 章 搜尋 |
| `algorithms.py` | 自己寫的合併排序（排推分建議）、二分搜尋（歌名開頭比對） | 第 4 章 遞迴、第 8 章 排序與搜尋 |
| `data_structures.py` | 自己寫的最小堆積 `MinHeap`、`top_k`（挑 B30／N20）、字典樹 `Trie`（和二分搜尋比較用） | 第 7 章 樹、第 5 章 堆疊（堆積是課程外的進階內容） |
| `planner.py` | 推分計畫：只推 K 首時推哪幾首最好；比較「直接取前 K 名」、貪婪法、窮舉法 | 第 3 章 演算法分析 |
| `benchmark.py` | 效能分析：實際量測比較次數和執行時間（也可以直接 `py benchmark.py`） | 第 3 章 演算法分析 |
| `analysis.py` | 目標分數、推分建議 | 第 3 章 演算法分析 |
| `storage.py` | 讀寫資料檔、產生書籤連結 | 第 3 章 模組 |
| `app.py` | 網頁介面（8 個分頁） | 第 9 章 GUI、事件驅動 |
| `bookmarklet/chuni_export.js` | 在 CHUNITHM-NET 上抓成績的書籤（唯一一段 JavaScript） | — |
| `updater.py` | 「更新歌曲資料」按鈕：下載最新定數表和版本資料，檢查沒問題才覆蓋 | 第 3 章 模組 |
| `tools/build_constants.py` | 終端機版的更新工具（也可以從定數表網頁解析） | — |
| `tools/build_song_info.py` | 只更新版本資料 `data/song_info.json` | — |
| `tools/prepare_upload.py` | 整理出要上傳到 GitHub 的檔案（不含個人資料），見 DEPLOY.md | — |
| `tests/test_rating.py` | 用真實截圖驗證公式：50 個譜面算出 16.7696，跟遊戲一致 | 講義第 1 章「用小例子檢查結果」 |
| `tests/test_structures.py` | 驗證堆積、字典樹、推分計畫：結果要和排序／二分搜尋／窮舉法一致 | — |

## 資料

- `data/constants.json`：定數表（Mate，6,958 個譜面），來源：chunisupport（[Qman11010101/constant-table](https://github.com/Qman11010101/constant-table) 的定數表網頁也是用這份產生的）
- 在自己電腦跑時只讀本機檔案、不會上網；要更新資料，到「設定」頁按「🔄 更新歌曲資料」，或執行 `py tools/build_constants.py`
- 雲端版（Streamlit Cloud）每天自動同步一次：有人打開網頁、資料超過一天沒更新時，自動下載最新的
- `data/song_info.json`：每首歌的版本與國際版收錄狀況，來源：[zvuc/otoge-db](https://github.com/zvuc/otoge-db)
- 新曲（N20）判斷：預設是「設定」頁選的目前版本（Mate）加入的歌；`data/new_songs.txt` 有填的話以它為準
- 國際版歌單：優先用書籤從官網抓到的歌單；沒有時用 otoge-db 的紀錄（otoge-db 的國際版資料可能比實際慢）
- `data/sample_*`：範例資料，取自一位玩家 2026/10/19 的截圖（X-VERSE-X 版本，玩家名稱已匿名）

## 程式設計文件（報告與投影片用）

放在 `docs/design/`，每張圖都有 PNG（貼進 Word／PowerPoint）和 SVG（放大不會糊）：

| 檔案 | 內容 |
|---|---|
| `uml_class_diagram` | UML 類別圖：所有類別的屬性、方法，以及彼此的關係 |
| `flowchart_1_system` | 流程圖 1：系統整體流程（書籤抓成績 → 上傳 → 計算 → 各分頁） |
| `flowchart_2_rating` | 流程圖 2：匯入成績與計算 Rating（雜湊表、二分搜尋、最小堆積） |
| `flowchart_3_plan_greedy` | 流程圖 3：推分計畫的貪婪法 |
| `pseudocode.md` | 10 段核心演算法的虛擬碼，標明對應的檔案、函式與時間複雜度 |

## 資料結構與演算法：選擇與實測（報告重點）

用一位玩家的真實成績（976 筆，未放入專案）與 `benchmark.py` 實測，數字會因電腦而略有不同。

| 問題 | 採用 | 比較過的做法 | 結果 |
|---|---|---|---|
| 從所有成績挑出 B30／N20 | 最小堆積 O(n log k) | 合併排序、內建 sorted，都是 O(n log n) | n = 1,000 時比較次數 3,859 vs 8,698（少 56%），n = 8,000 時少 80%；但內建 sorted 是 C 寫的，實際時間最快 |
| 用（被截斷的）歌名開頭找歌 | 二分搜尋 O(m log n) | 線性搜尋 O(n·m)、字典樹 O(m + 子樹大小) | 1,700 首歌時二分搜尋最快；字典樹在只打 1 個字時慢約 7～8 倍（要走完整棵子樹），所以不採用 |
| 用完整歌名查譜面 | 字典（雜湊表）O(1) | 串列逐一比對 O(n) | 0.03 vs 約 12 微秒 |
| 要打幾分才能達到某個 Rating | 二分搜尋 O(log S) | 從 0 分一分一分試 O(S) | 約 20 次 vs 最多 101 萬次（S = 1,010,000） |
| 只推 K 首時推哪幾首 | 貪婪法 O(K·M·F) | 直接取前 K 名、窮舉法 O(C(M,K)·F) | 真實資料 12 種情況中，直接取前 K 名有 4 次比較差；貪婪法 12/12 和窮舉法一樣好（隨機測試 40/40） |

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
py tests/test_structures.py
py benchmark.py
```
