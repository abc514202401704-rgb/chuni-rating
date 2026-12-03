"""
rating.py — CHUNITHM 的 Rating 公式（VERSE 之後的版本）

為了避免小數誤差，程式內部一律用「× 100 的整數」計算：
    定數 14.8  → 1480
    單曲 16.92 → 1692
最後要顯示時才除以 100。
"""

# 評價門檻：(最低分數, 評價名稱)，由高到低排列
GRADES = [
    (1_009_000, "SSS+"),
    (1_007_500, "SSS"),
    (1_005_000, "SS+"),
    (1_000_000, "SS"),
    (990_000, "S+"),
    (975_000, "S"),
    (950_000, "AAA"),
    (925_000, "AA"),
    (900_000, "A"),
    (800_000, "BBB"),
    (700_000, "BB"),
    (600_000, "B"),
    (500_000, "C"),
    (0, "D"),
]

MAX_SCORE = 1_010_000


def grade(score: int) -> str:
    """把分數換成評價（SSS、SS+ ...）。"""
    for threshold, name in GRADES:
        if score >= threshold:
            return name
    return "D"


def single_rating_x100(const_x100: int, score: int) -> int:
    """
    計算單一譜面的 Rating（× 100 的整數）。

    分數越高，加成越多；每個區間的加法規則不同：
      SSS+ (1,009,000 以上)   定數 + 2.15
      SSS  (1,007,500 ~)      定數 + 2.00，每 100 分 +0.01
      SS+  (1,005,000 ~)      定數 + 1.50，每  50 分 +0.01
      SS   (1,000,000 ~)      定數 + 1.00，每 100 分 +0.01
      S+   (  990,000 ~)      定數 + 0.60，每 250 分 +0.01
      S    (  975,000 ~)      定數 + 0.00，每 250 分 +0.01
      更低的分數會從定數往下扣
    """
    c, s = const_x100, score
    if s >= 1_009_000:
        r = c + 215
    elif s >= 1_007_500:
        r = c + 200 + (s - 1_007_500) // 100
    elif s >= 1_005_000:
        r = c + 150 + (s - 1_005_000) // 50
    elif s >= 1_000_000:
        r = c + 100 + (s - 1_000_000) // 100
    elif s >= 990_000:
        r = c + 60 + (s - 990_000) // 250
    elif s >= 975_000:
        r = c + (s - 975_000) // 250
    elif s >= 925_000:
        r = c - 300 + (s - 925_000) * 300 // 50_000
    elif s >= 900_000:
        r = c - 500 + (s - 900_000) * 200 // 25_000
    elif s >= 800_000:
        half = (c - 500) // 2
        r = half + (s - 800_000) * half // 100_000
    elif s >= 500_000:
        half = (c - 500) // 2
        r = (s - 500_000) * half // 300_000
    else:
        r = 0
    return max(r, 0)


def single_rating(const: float, score: int) -> float:
    """方便使用的版本：傳入小數定數，回傳小數 Rating。"""
    return single_rating_x100(round(const * 100), score) / 100


def score_needed(const: float, target_rating: float) -> int | None:
    """
    要打幾分，單曲 Rating 才會 >= target_rating？
    用「二分搜尋」（講義第 8 章）：因為分數越高 Rating 一定不會變低，
    所以可以每次把搜尋範圍砍半，大約 20 次就能找到答案。
    做不到（打滿分也不夠）就回傳 None。
    """
    c = round(const * 100)
    target = round(target_rating * 100)
    if single_rating_x100(c, MAX_SCORE) < target:
        return None
    low, high = 0, MAX_SCORE
    while low < high:
        mid = (low + high) // 2
        if single_rating_x100(c, mid) >= target:
            high = mid
        else:
            low = mid + 1
    return low


def max_rating(const: float) -> float:
    """這個譜面理論上能拿到的最高單曲 Rating（SSS+）。"""
    return single_rating(const, MAX_SCORE)
