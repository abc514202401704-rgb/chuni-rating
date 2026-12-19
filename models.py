"""
models.py — 查分器用到的類別（對應講義第 2 章 物件導向）

    Chart          一個譜面（某首歌的某個難度），知道自己的定數
    Score          玩家在某個譜面上的成績，會算出自己的單曲 Rating
    ConstantTable  定數表：用 (歌名, 難度) 查到 Chart
    Player         玩家：擁有很多 Score，會算出 B30、N20 和總 Rating
"""
import json
import unicodedata
from datetime import datetime
from pathlib import Path

from algorithms import binary_search_titles
from data_structures import top_k
from rating import grade, single_rating_x100

DIFFS = ["BAS", "ADV", "EXP", "MAS", "ULT"]
DIFF_NAMES = {
    "BAS": "BASIC",
    "ADV": "ADVANCED",
    "EXP": "EXPERT",
    "MAS": "MASTER",
    "ULT": "ULTIMA",
}
BEST_COUNT = 30  # 舊曲最佳 30 個譜面
NEW_COUNT = 20   # 新曲最佳 20 個譜面


def normalize(title: str) -> str:
    """把歌名轉成統一格式再比對（全形半形、大小寫、空白都不影響）。"""
    t = unicodedata.normalize("NFKC", title).casefold()
    return "".join(t.split())


class Chart:
    def __init__(self, title: str, diff: str, const: float, is_new: bool = False,
                 version: str = "", intl: bool = True):
        self.title = title
        self.diff = diff
        self.const = const
        self.is_new = is_new    # 是否為當前版本的新曲（算進 N20）
        self.version = version  # 這首歌在日版是哪個版本加入的，例如 "Mate"
        self.intl = intl        # otoge-db 記錄的「國際版有沒有這首歌」

    @property
    def const_x100(self) -> int:
        return round(self.const * 100)

    def __repr__(self):
        return f"Chart({self.title!r}, {self.diff}, {self.const})"


class Score:
    def __init__(self, chart: Chart, score: int, lamp: str = ""):
        self.chart = chart
        self.score = score
        self.lamp = lamp  # "", "FC", "AJ"

    @property
    def rating_x100(self) -> int:
        return single_rating_x100(self.chart.const_x100, self.score)

    @property
    def rating(self) -> float:
        return self.rating_x100 / 100

    @property
    def grade(self) -> str:
        return grade(self.score)

    def __repr__(self):
        return f"Score({self.chart.title!r}, {self.chart.diff}, {self.score})"


class ConstantTable:
    """定數表。內部用字典 (dict) 存放，查詢時間是 O(1)。"""

    def __init__(self, charts: list[Chart], versions: list[str] | None = None,
                 new_rule: str = ""):
        self.charts = charts
        self.versions = versions or []  # 由舊到新的版本名稱
        self.new_rule = new_rule        # 說明「新曲」是怎麼判斷的，顯示在網頁上
        self._index = {(normalize(c.title), c.diff): c for c in charts}
        # 排序好的歌名清單，給二分搜尋用
        self.sorted_keys = sorted({normalize(c.title) for c in charts})

    @classmethod
    def load(cls, constants_path: Path, new_songs_text: str | None = None,
             song_info_path: Path | None = None, current_version: str = ""):
        """
        讀定數表，並幫每個譜面補上「版本」和「國際版有沒有」。
        哪些歌算新曲（N20）：
          1. 新曲清單（new_songs_text）有填 → 以它為準（國際版和日版的新曲範圍不同時，用它來修正）
          2. 沒填 → 版本等於 current_version 的歌就是新曲
        """
        with open(constants_path, encoding="utf-8") as f:
            rows = json.load(f)
        info = {"versions": [], "songs": {}}
        if song_info_path and song_info_path.exists():
            with open(song_info_path, encoding="utf-8") as f:
                info = json.load(f)
        new_titles = parse_new_song_titles(new_songs_text or "")
        if new_titles:
            rule = f"依新曲清單（{len(new_titles)} 首）"
        elif current_version:
            rule = f"依版本：{current_version} 的歌算新曲"
        else:
            rule = ""

        charts = []
        for r in rows:
            key = normalize(r["title"])
            song = info["songs"].get(key, {})
            version = song.get("version", "")
            is_new = key in new_titles if new_titles else (bool(current_version) and version == current_version)
            charts.append(Chart(r["title"], r["diff"], r["const"], is_new,
                                version, song.get("intl", True)))
        return cls(charts, info["versions"], rule)

    def find(self, title: str, diff: str) -> Chart | None:
        """找譜面。完全對不到時，試試看「歌名開頭」是否唯一對應（處理被截斷的歌名）。"""
        key = normalize(title)
        chart = self._index.get((key, diff))
        if chart:
            return chart
        # 用二分搜尋（講義第 8 章）在排序好的歌名裡找「以 key 開頭」的歌，O(m log n)。
        # 我們也試過字典樹（data_structures.Trie），但實測在 1,700 首歌時二分搜尋比較快，
        # 比較見「效能分析」分頁
        titles = binary_search_titles(self.sorted_keys, key) if key else []
        candidates = [self._index[(t, diff)] for t in titles if (t, diff) in self._index]
        if len(candidates) == 1:
            return candidates[0]
        return None

    def titles(self) -> list[str]:
        return sorted({c.title for c in self.charts})


class Player:
    def __init__(self, name: str, scores: list[Score], exported_at: str = "",
                 unmatched: list[dict] | None = None, songs: set[str] | None = None):
        self.name = name
        self.scores = scores
        self.exported_at = exported_at or datetime.now().isoformat(timespec="seconds")
        self.unmatched = unmatched or []  # 定數表裡找不到的成績
        # 國際版有的歌名（整理過格式）。舊的匯出檔沒有這份清單，就是 None，代表不過濾
        self.songs = songs

    def has_song(self, chart: Chart) -> bool:
        """這首歌國際版有沒有？定數表是日版的，會有國際版還沒有的歌。"""
        return self.songs is None or normalize(chart.title) in self.songs

    def available(self, chart: Chart, region: str) -> bool:
        """
        依選擇的歌單判斷這首歌要不要列出來。
          region = "jp"   → 日版歌單：定數表上的歌全部列出
          region = "intl" → 國際版歌單：優先用書籤從官網抓到的歌單（最準），
                            舊的匯出檔沒有歌單時，改用 otoge-db 的紀錄
        """
        if region == "jp":
            return True
        if self.songs is not None:
            return normalize(chart.title) in self.songs
        return chart.intl

    # ---------- 讀取書籤匯出的檔案 ----------
    @classmethod
    def from_export(cls, data: dict, table: ConstantTable) -> "Player":
        scores, unmatched = [], []
        for row in data.get("scores", []):
            chart = table.find(row["title"], row["diff"])
            if chart is None:
                unmatched.append(row)
                continue
            scores.append(Score(chart, int(row["score"]), row.get("lamp", "")))

        songs = None
        if data.get("songs"):
            songs = set()
            for title in data["songs"]:
                # 先對到定數表上的歌名（官網的歌名可能被截斷），對不到就用原本的
                chart = table.find(title, "MAS") or table.find(title, "BAS")
                songs.add(normalize(chart.title if chart else title))
        return cls(data.get("player", "玩家"), scores, data.get("exported_at", ""), unmatched, songs)

    # ---------- Rating 計算 ----------
    def best_frame(self) -> list[Score]:
        """
        舊曲最佳 30（B30）：用最小堆積取前 30 名，O(n log 30)。
        （不用把全部成績排序，排序是 O(n log n)，比較見「效能分析」分頁）
        """
        old = [s for s in self.scores if not s.chart.is_new]
        return top_k(old, BEST_COUNT, key=lambda s: s.rating_x100)

    def new_frame(self) -> list[Score]:
        """新曲最佳 20（N20），做法同上。"""
        new = [s for s in self.scores if s.chart.is_new]
        return top_k(new, NEW_COUNT, key=lambda s: s.rating_x100)

    @staticmethod
    def total_from_frames(best_x100: list[int], new_x100: list[int]) -> float:
        """總 Rating = (B30 總和 + N20 總和) ÷ 50，取到小數第 4 位（無條件捨去）。"""
        total = sum(best_x100) + sum(new_x100)
        return (total * 100 // (BEST_COUNT + NEW_COUNT)) / 10000

    @property
    def rating(self) -> float:
        return self.total_from_frames(
            [s.rating_x100 for s in self.best_frame()],
            [s.rating_x100 for s in self.new_frame()],
        )

    @staticmethod
    def average(frame: list[Score]) -> float:
        if not frame:
            return 0.0
        return sum(s.rating_x100 for s in frame) * 100 // len(frame) / 10000


def parse_new_song_titles(text: str) -> set[str]:
    """新曲清單：一行一首歌名，# 開頭的是註解。"""
    titles = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            titles.add(normalize(line))
    return titles
