# 中二節奏查分器：核心演算法虛擬碼

每段虛擬碼都標出對應的程式檔案和函式，可以直接對照程式碼。
符號：`←` 表示指定，`//` 後面是註解，n 是成績筆數，m 是歌名長度。

---

## 1. 單曲 Rating 計算

對應：`rating.py` → `single_rating_x100(const_x100, score)`
時間複雜度：O(1)

為了避免小數誤差，所有 Rating 都乘以 100 後用整數計算（定數 14.8 存成 1480）。

```
函式 單曲Rating(c, s)            // c = 定數 × 100，s = 分數
    如果 s ≥ 1,009,000：  r ← c + 215
    否則如果 s ≥ 1,007,500：r ← c + 200 + ⌊(s − 1,007,500) / 100⌋
    否則如果 s ≥ 1,005,000：r ← c + 150 + ⌊(s − 1,005,000) / 50⌋
    否則如果 s ≥ 1,000,000：r ← c + 100 + ⌊(s − 1,000,000) / 100⌋
    否則如果 s ≥ 990,000：  r ← c + 60  + ⌊(s − 990,000) / 250⌋
    否則如果 s ≥ 975,000：  r ← c       + ⌊(s − 975,000) / 250⌋
    否則：                  r ← 依較低分數的公式從定數往下扣
    回傳 max(r, 0)
```

---

## 2. 反推「要打幾分」：二分搜尋

對應：`rating.py` → `score_needed(const, target_rating)`
時間複雜度：O(log S)，S = 1,010,000（滿分），約 20 次
對照做法：從 0 分一分一分往上試，O(S)，最多約 101 萬次

可以用二分搜尋的原因：分數越高，單曲 Rating 一定不會變低（單調遞增）。

```
函式 所需分數(定數, 目標)
    如果 單曲Rating(定數, 1,010,000) < 目標：
        回傳 無                    // 打滿分也達不到
    low ← 0
    high ← 1,010,000
    當 low < high：
        mid ← ⌊(low + high) / 2⌋
        如果 單曲Rating(定數, mid) ≥ 目標：
            high ← mid             // mid 夠了，答案在左半邊（含 mid）
        否則：
            low ← mid + 1          // mid 不夠，答案在右半邊
    回傳 low                       // 達到目標的最低分數
```

---

## 3. 挑出 B30／N20：最小堆積取前 k 名

對應：`data_structures.py` → `top_k(items, k, key)`、`MinHeap`
使用處：`models.py` → `Player.best_frame()`（k = 30）、`Player.new_frame()`（k = 20）
時間複雜度：O(n log k)；空間 O(k)
對照做法：全部排序後取前 k 個，O(n log n)

```
函式 前k名(items, k)
    heap ← 空的最小堆積              // 堆頂永遠是目前的第 k 名（門檻）
    對每個 item（第 seq 個）：
        entry ← (item 的 Rating, −seq, item)   // 同分時先出現的保留
        如果 heap 的大小 < k：
            heap.push(entry)                     // O(log k)
        否則如果 entry > heap.peek()：           // 比門檻高
            heap.replace(entry)                  // 踢掉門檻、放入新的，O(log k)
    result ← 空串列
    當 heap 不是空的：
        把 heap.pop() 加到 result               // 由小到大取出
    回傳 反轉(result)                           // 變成由大到小
```

最小堆積的兩個基本操作（`MinHeap._sift_up`、`MinHeap._sift_down`）：

```
// 堆積存在陣列 A 裡：位置 i 的父節點是 ⌊(i−1)/2⌋，子節點是 2i+1 和 2i+2

函式 往上浮(i)                       // push 之後呼叫
    當 i > 0 且 A[i] < A[⌊(i−1)/2⌋]：
        交換 A[i] 和 A[⌊(i−1)/2⌋]
        i ← ⌊(i−1)/2⌋

函式 往下沉(i)                       // pop、replace 之後呼叫
    重複：
        smallest ← i、左右子節點中最小的那個位置
        如果 smallest = i：結束
        交換 A[i] 和 A[smallest]
        i ← smallest
```

---

## 4. 成績對應到譜面：雜湊表＋二分搜尋

對應：`models.py` → `ConstantTable.find(title, diff)`、`algorithms.py` → `binary_search_titles`
時間複雜度：完全符合時 O(m)（雜湊表）；歌名被截斷時 O(m log n)
對照做法：線性搜尋 O(n·m)；字典樹 O(m + 子樹大小)（實測在本專案規模較慢，見效能分析）

```
函式 找譜面(title, diff)
    key ← 整理格式(title)                     // 全形轉半形、轉小寫、去空白
    如果 (key, diff) 在字典 _index 裡：
        回傳 _index[(key, diff)]              // O(1) 雜湊查詢
    titles ← 開頭搜尋(sorted_keys, key)       // 歌名可能被官網截斷
    candidates ← titles 中有 diff 難度的譜面
    如果 candidates 剛好只有 1 個：回傳 它
    否則：回傳 無                             // 對不到或不確定是哪一首

函式 開頭搜尋(已排序的歌名 L, prefix)
    low ← 0，high ← L 的長度
    當 low < high：                           // 二分搜尋第一個 ≥ prefix 的位置
        mid ← ⌊(low + high) / 2⌋
        如果 L[mid] < prefix：low ← mid + 1
        否則：high ← mid
    results ← 空串列
    當 low < L 的長度 且 L[low] 以 prefix 開頭：
        把 L[low] 加到 results；low ← low + 1
    回傳 results
```

---

## 5. 總 Rating

對應：`models.py` → `Player.total_from_frames`、`Player.rating`
時間複雜度：O(n log 30)（主要花在挑 B30／N20）

```
函式 總Rating(player)
    B ← 前k名(舊曲的成績, 30)
    N ← 前k名(新曲的成績, 20)
    total ← B 的 Rating 總和 + N 的 Rating 總和     // 都是 × 100 的整數
    回傳 ⌊total × 100 / 50⌋ / 10000                 // 取到小數第 4 位，無條件捨去
```

---

## 6. 推分計畫：快速試算

對應：`planner.py` → `PlanEvaluator.rating(charts)`、`PlanEvaluator._frame_sum`
時間複雜度：初始化 O(n log n) 只做一次；之後每次試算 O(30 + K)
對照做法：每次都把分數改掉再整個重算，O(n log 30)

```
// 初始化：舊曲、新曲的單曲 Rating 各自由高到低排序一次，存在 pools

函式 試算(changed)                    // changed = 這次要推到目標分數的譜面
    對 舊曲（上限 30）和 新曲（上限 20）各做一次：
        values ← 空串列
        依序走過這一堆排好的 (Rating, 譜面)：
            如果 譜面在 changed 裡：跳過
            把 Rating 加到 values
            如果 values 已經有「上限」個：停止
        把 changed 中屬於這一堆的譜面的「推完後 Rating」加到 values
        由大到小排序 values，只留前「上限」個
    回傳 總Rating 公式(舊曲的 values, 新曲的 values)
```

---

## 7. 推分計畫：貪婪法

對應：`planner.py` → `plan_greedy(ev, candidates, k, base)`
時間複雜度：O(K · M · (30 + K))，M = 候選譜面數
實測：M = 238、K = 3 時約 700 次試算

```
函式 貪婪法(candidates, K)
    chosen ← 空串列
    current ← 目前的總 Rating
    重複 K 次：
        best ← 無
        best_rating ← current
        對 candidates 中每個還沒選的 c：
            r ← 試算(chosen + [c])
            如果 r > best_rating：
                best ← c；best_rating ← r
        如果 best 是 無：結束迴圈         // 再推任何一首都不會漲
        把 best 加到 chosen
        從 candidates 移除 best
        current ← best_rating
    回傳 chosen
```

---

## 8. 推分計畫：窮舉法（用來驗證貪婪法）

對應：`planner.py` → `plan_exhaustive(ev, candidates, k)`
時間複雜度：O(C(M, K) · (30 + K))，組合數會爆炸
實測：只在單獨漲幅前 15 名中窮舉，K = 5 時 C(15, 5) = 3,003 種組合；
若在全部 238 個候選中選 3 首，要試 2,218,636 種組合

```
函式 窮舉法(candidates, K)
    best ← 空串列
    best_rating ← −∞
    對 candidates 中「每一種選 K 個的組合」combo：
        r ← 試算(combo)
        如果 r > best_rating：
            best ← combo；best_rating ← r
    回傳 best                         // 保證是這些候選中的最佳解
```

結果：用真實成績測 12 種情況，貪婪法 12 次都和窮舉法一樣好；隨機資料 40 次也全部一樣。
「直接取推分建議的前 K 名」則有 4 次比較差，原因是同時推的歌會搶同一個框內的位置。

---

## 9. 推分建議的排序：合併排序

對應：`algorithms.py` → `merge_sort(items, key, reverse)`；使用處：`analysis.py` → `recommendations`
時間複雜度：O(n log n)，穩定排序（同分時保持原本順序）

```
函式 合併排序(L)
    如果 L 的長度 ≤ 1：回傳 L
    mid ← ⌊L 的長度 / 2⌋
    left ← 合併排序(L[0 … mid−1])      // 遞迴
    right ← 合併排序(L[mid … 結尾])
    回傳 合併(left, right)

函式 合併(left, right)
    merged ← 空串列；i ← 0；j ← 0
    當 i < left 的長度 且 j < right 的長度：
        如果 left[i] ≤ right[j]：把 left[i] 加到 merged；i ← i + 1
        否則：把 right[j] 加到 merged；j ← j + 1
    把 left、right 剩下的部分接到 merged 後面
    回傳 merged
```

---

## 10. 比較用：字典樹開頭搜尋

對應：`data_structures.py` → `Trie.starts_with(prefix)`（只在 `benchmark.py` 中使用）
時間複雜度：O(m + 子樹的節點數)

```
函式 字典樹開頭搜尋(prefix)
    node ← root
    對 prefix 的每個字 ch：               // 沿著路徑往下走，O(m)
        如果 node 沒有 ch 這個子節點：回傳 空串列
        node ← node 的子節點 ch
    results ← 空串列
    stack ← [node]                         // 用堆疊做深度優先搜尋
    當 stack 不是空的：
        current ← stack.pop()
        把 current 存的歌名加到 results
        把 current 的所有子節點放進 stack
    回傳 results
```

為什麼程式最後不用字典樹：只輸入 1～2 個字時，底下的子樹很大，要走過的節點很多；
在 1,710 首歌的規模下，實測二分搜尋在每種輸入長度都比較快（只打 1 個字時快約 7～8 倍）。
