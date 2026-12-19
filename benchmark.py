"""
benchmark.py — 效能分析：實際量測不同資料結構與演算法的執行時間

    1. 取前 k 名（B30）：合併排序 vs Python 內建排序 vs 最小堆積
    2. 用歌名開頭找歌：線性搜尋 vs 二分搜尋 vs 字典樹
    3. 用完整歌名查譜面：線性搜尋 vs 字典（雜湊表）

在終端機執行可以直接看到結果：
    py benchmark.py
網頁的「⏱️ 效能分析」分頁也會呼叫這裡的函式並畫圖。
"""
import random
import time

from algorithms import binary_search_titles, merge_sort
from data_structures import Trie, top_k


def _best_time(fn, repeat: int = 3) -> float:
    """執行 repeat 次，取最快的一次（毫秒），減少電腦忙碌造成的誤差。"""
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1000


class Counted:
    """包一層的數字：每被比較一次就把計數器 +1，用來數演算法做了幾次比較。"""
    count = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def _cmp(self, other, op):
        Counted.count += 1
        return op(self.v, other.v)

    def __lt__(self, o): return self._cmp(o, lambda a, b: a < b)
    def __le__(self, o): return self._cmp(o, lambda a, b: a <= b)
    def __gt__(self, o): return self._cmp(o, lambda a, b: a > b)
    def __ge__(self, o): return self._cmp(o, lambda a, b: a >= b)
    def __eq__(self, o): return self._cmp(o, lambda a, b: a == b)


def count_comparisons(sizes=(250, 500, 1000, 2000, 4000, 8000), k: int = 30, seed: int = 1) -> list[dict]:
    """
    數「比較次數」而不是量時間：比較次數只跟演算法有關，
    不受「Python 內建函式是用 C 寫的所以特別快」影響，更能看出複雜度的差別。
    """
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        data = [Counted(rng.randint(0, 1800)) for _ in range(n)]
        for name, fn in (("合併排序 O(n log n)", lambda: merge_sort(data, reverse=True)[:k]),
                         ("內建 sorted O(n log n)", lambda: sorted(data, reverse=True)[:k]),
                         ("最小堆積 O(n log k)", lambda: top_k(data, k))):
            Counted.count = 0
            fn()
            rows.append({"n": n, "方法": name, "比較次數": Counted.count})
    return rows


def bench_top_k(sizes=(250, 500, 1000, 2000, 4000, 8000), k: int = 30, seed: int = 1) -> list[dict]:
    """從 n 個隨機單曲 Rating 中取出前 k 名。"""
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        data = [rng.randint(0, 1800) for _ in range(n)]
        rows.append({"n": n, "方法": "合併排序 O(n log n)",
                     "毫秒": _best_time(lambda: merge_sort(data, reverse=True)[:k])})
        rows.append({"n": n, "方法": "內建 sorted O(n log n)",
                     "毫秒": _best_time(lambda: sorted(data, reverse=True)[:k])})
        rows.append({"n": n, "方法": "最小堆積 O(n log k)",
                     "毫秒": _best_time(lambda: top_k(data, k))})
    return rows


def bench_prefix_search(titles: list[str], queries: int = 300, seed: int = 2) -> list[dict]:
    """用真實歌名的前 1～4 個字當搜尋字串，比較三種找法。"""
    rng = random.Random(seed)
    sorted_titles = sorted(titles)
    trie = Trie()
    for t in sorted_titles:
        trie.insert(t, t)
    prefixes = [t[:rng.randint(1, 4)] for t in rng.sample(sorted_titles, min(queries, len(sorted_titles)))]

    def linear():
        for p in prefixes:
            [t for t in sorted_titles if t.startswith(p)]

    def binary():
        for p in prefixes:
            binary_search_titles(sorted_titles, p)

    def by_trie():
        for p in prefixes:
            trie.starts_with(p)

    # 先確認三種做法找到的結果完全一樣，再比較速度
    for p in prefixes[:50]:
        a = sorted(t for t in sorted_titles if t.startswith(p))
        assert a == sorted(binary_search_titles(sorted_titles, p)) == sorted(trie.starts_with(p))

    n = len(prefixes)
    return [
        {"方法": "線性搜尋 O(n·m)", "每次查詢（微秒）": _best_time(linear) * 1000 / n},
        {"方法": "二分搜尋 O(m log n + r)", "每次查詢（微秒）": _best_time(binary) * 1000 / n},
        {"方法": "字典樹 O(m + 子樹大小)", "每次查詢（微秒）": _best_time(by_trie) * 1000 / n},
    ]


def bench_prefix_by_length(titles: list[str], lengths=(1, 2, 4, 8, 16), seed: int = 5) -> list[dict]:
    """
    搜尋字串長度不同時，二分搜尋和字典樹誰比較快？
    字典樹要把「整棵子樹」走完：字串很短（例如只打 1 個字）時，子樹很大，就會變慢。
    """
    rng = random.Random(seed)
    sorted_titles = sorted(titles)
    trie = Trie()
    for t in sorted_titles:
        trie.insert(t, t)
    rows = []
    for length in lengths:
        qs = [t[:length] for t in rng.sample(sorted_titles, min(400, len(sorted_titles))) if len(t) >= length][:300]
        for name, fn in (("二分搜尋", lambda q: binary_search_titles(sorted_titles, q)),
                         ("字典樹", lambda q: trie.starts_with(q))):
            ms = _best_time(lambda: [fn(q) for q in qs])
            rows.append({"字數": length, "方法": name, "每次查詢（微秒）": ms * 1000 / len(qs)})
    return rows


def bench_exact_lookup(titles: list[str], queries: int = 300, seed: int = 3) -> list[dict]:
    """用完整歌名找譜面。"""
    rng = random.Random(seed)
    keys = rng.sample(titles, min(queries, len(titles)))
    as_list = list(titles)
    as_dict = {t: True for t in titles}

    def linear():
        for k in keys:
            for t in as_list:
                if t == k:
                    break

    def by_dict():
        for k in keys:
            as_dict.get(k)

    n = len(keys)
    return [
        {"方法": "串列逐一比對 O(n)", "每次查詢（微秒）": _best_time(linear) * 1000 / n},
        {"方法": "字典（雜湊表）O(1)", "每次查詢（微秒）": _best_time(by_dict) * 1000 / n},
    ]


if __name__ == "__main__":
    import storage
    from models import ConstantTable

    table = ConstantTable.load(storage.CONSTANTS)
    print("== 取前 30 名（毫秒）==")
    for r in bench_top_k():
        print(f"n={r['n']:>5}  {r['方法']:<24}{r['毫秒']:8.3f}")
    print("\n== 取前 30 名的比較次數 ==")
    for r in count_comparisons():
        print(f"n={r['n']:>5}  {r['方法']:<24}{r['比較次數']:>10,}")
    print("\n== 用歌名開頭找歌（每次查詢，微秒）==")
    for r in bench_prefix_search(table.sorted_keys):
        print(f"{r['方法']:<26}{r['每次查詢（微秒）']:8.2f}")
    print("\n== 搜尋字串長度 vs 速度（微秒）==")
    for r in bench_prefix_by_length(table.sorted_keys):
        print(f"{r['字數']:>3} 個字  {r['方法']:<8}{r['每次查詢（微秒）']:8.2f}")
    print("\n== 用完整歌名查譜面（每次查詢，微秒）==")
    for r in bench_exact_lookup(table.sorted_keys):
        print(f"{r['方法']:<26}{r['每次查詢（微秒）']:8.2f}")
