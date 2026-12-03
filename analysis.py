"""
analysis.py — 目標分數計算與推分建議
"""
from algorithms import merge_sort
from models import BEST_COUNT, NEW_COUNT, Chart, ConstantTable, Player
from rating import score_needed, single_rating_x100

# 目標分數頁面會列出的評價門檻
TARGET_GRADES = [
    ("S", 975_000),
    ("S+", 990_000),
    ("SS", 1_000_000),
    ("SS+", 1_005_000),
    ("SSS", 1_007_500),
    ("SSS+", 1_009_000),
]


class RatingContext:
    """把玩家目前的 B30 / N20 先算好存起來，之後要試算很多次時就不用重算。"""

    def __init__(self, player: Player):
        self.player = player
        self.best = player.best_frame()
        self.new = player.new_frame()
        self.best_x100 = [s.rating_x100 for s in self.best]
        self.new_x100 = [s.rating_x100 for s in self.new]
        self.rating = Player.total_from_frames(self.best_x100, self.new_x100)
        # 用字典快速查「這個譜面我現在打幾分」
        self.score_of = {(s.chart.title, s.chart.diff): s for s in player.scores}

    def frame_for(self, chart: Chart):
        if chart.is_new:
            return self.new, self.new_x100, NEW_COUNT
        return self.best, self.best_x100, BEST_COUNT

    def cutoff_x100(self, chart: Chart) -> int:
        """要進入這個框，至少要超過的單曲 Rating（框還沒滿就是 0）。"""
        frame, values, cap = self.frame_for(chart)
        return values[-1] if len(values) >= cap else 0

    def in_frame(self, chart: Chart) -> bool:
        frame, _, _ = self.frame_for(chart)
        return any(s.chart is chart for s in frame)

    def rating_if(self, chart: Chart, new_score: int) -> float:
        """如果這個譜面打到 new_score，總 Rating 會變成多少？"""
        frame, values, cap = self.frame_for(chart)
        new_value = single_rating_x100(chart.const_x100, new_score)
        values = list(values)
        idx = next((i for i, s in enumerate(frame) if s.chart is chart), None)
        if idx is not None:  # 已經在框內 → 取比較高的那個
            values[idx] = max(values[idx], new_value)
        elif len(values) < cap:  # 框還沒滿 → 直接放進去
            values.append(new_value)
        elif new_value > min(values):  # 框滿了 → 擠掉最低的
            values[values.index(min(values))] = new_value
        if chart.is_new:
            return Player.total_from_frames(self.best_x100, values)
        return Player.total_from_frames(values, self.new_x100)

    def current_score(self, chart: Chart) -> int:
        s = self.score_of.get((chart.title, chart.diff))
        return s.score if s else 0


def target_table(ctx: RatingContext, chart: Chart) -> list[dict]:
    """單一譜面：打到各評價時，單曲 Rating 與總 Rating 會是多少。"""
    current = ctx.current_score(chart)
    rows = []
    for name, threshold in TARGET_GRADES:
        new_total = ctx.rating_if(chart, threshold)
        rows.append({
            "評價": name,
            "需要分數": threshold,
            "單曲 Rating": single_rating_x100(chart.const_x100, threshold) / 100,
            "總 Rating": new_total,
            "總 Rating 變化": round(new_total - ctx.rating, 4),
            "已達成": current >= threshold,
        })
    return rows


def score_to_enter_frame(ctx: RatingContext, chart: Chart) -> int | None:
    """要打幾分才能擠進框（比框內最低的高 0.01）。已經在框內就回傳 None。"""
    if ctx.in_frame(chart):
        return None
    cutoff = ctx.cutoff_x100(chart)
    return score_needed(chart.const, (cutoff + 1) / 100)


def recommendations(ctx: RatingContext, table: ConstantTable, goal_score: int = 1_007_500,
                    only_played: bool = False, min_const: float = 0.0,
                    region: str = "intl") -> list[dict]:
    """
    推分建議：找出「打到 goal_score（預設 SSS）時，總 Rating 會上升」的譜面，
    依照上升幅度由大到小排序。region 決定用國際版還是日版歌單。
    """
    rows = []
    for chart in table.charts:
        if chart.diff not in ("EXP", "MAS", "ULT") or chart.const < min_const:
            continue
        if not ctx.player.available(chart, region):  # 不在選擇的歌單裡（例如國際版還沒有的歌）
            continue
        current = ctx.current_score(chart)
        if current >= goal_score:
            continue
        if only_played and current == 0:
            continue
        gain = ctx.rating_if(chart, goal_score) - ctx.rating
        if gain <= 0:
            continue
        rows.append({
            "歌名": chart.title,
            "難度": chart.diff,
            "定數": chart.const,
            "版本": chart.version,
            "新曲": "✓" if chart.is_new else "",
            "目前分數": current,
            "進框所需分數": score_to_enter_frame(ctx, chart),
            "打到目標後 Rating +": round(gain, 4),
        })
    return merge_sort(rows, key=lambda r: r["打到目標後 Rating +"], reverse=True)
