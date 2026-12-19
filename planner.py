"""
planner.py — 推分計畫：如果這陣子只打算推 K 首歌，推哪 K 首能讓總 Rating 漲最多？

為什麼不能直接拿「推分建議」的前 K 名？
    推分建議是「一次只推一首」時各自能漲多少。但同時推好幾首時，它們會互相影響：
    例如兩首新歌都想擠掉 B30 的第 30 名，第一首擠掉後，第二首要擠的就變成原本的第 29 名，
    漲幅會比單獨算時少。所以「各自漲幅相加」會高估，選出來的組合也不一定最好。

這裡比較三種做法：
    1. 直接取前 K 名（naive）     不考慮互相影響            O(M log M)
    2. 貪婪法（greedy）           每一輪挑「現在推它漲最多」的歌，重算後再挑下一首
                                   O(K · M · F)
    3. 窮舉法（exhaustive）       把候選中所有 K 首的組合都試一遍，保證找到最佳解
                                   O(C(M, K) · F)，M 或 K 一變大就會爆炸
    M = 候選歌曲數，F = 計算一次總 Rating 的成本（約 30 + K）
"""
import time
from itertools import combinations

from models import BEST_COUNT, NEW_COUNT, Player
from rating import single_rating_x100


class PlanEvaluator:
    """
    快速計算「如果這幾首歌都推到目標分數，總 Rating 會是多少」。

    先把舊曲、新曲的單曲 Rating 各自由高到低排好（只做一次）。
    之後每次試算，只要從排好的清單拿前 30（或 20）個沒被改動的，
    再加上被改動的歌的新 Rating，取前 30 個加總，所以每次只要 O(30 + K)。
    """

    def __init__(self, player: Player, goal_score: int):
        self.goal_score = goal_score
        pools = {False: [], True: []}  # is_new → [(rating_x100, chart)]
        for s in player.scores:
            pools[s.chart.is_new].append((s.rating_x100, s.chart))
        for v in pools.values():
            v.sort(key=lambda x: x[0], reverse=True)
        self.pools = pools
        self.current = {s.chart: s.rating_x100 for s in player.scores}
        self.evaluations = 0  # 記錄總共試算了幾次，報告時可以比較

    def new_value(self, chart) -> int:
        """推到目標後的單曲 Rating（如果本來就比較高，就維持原本的）。"""
        return max(self.current.get(chart, 0), single_rating_x100(chart.const_x100, self.goal_score))

    def _frame_sum(self, is_new: bool, changed: list) -> list[int]:
        cap = NEW_COUNT if is_new else BEST_COUNT
        changed_set = set(changed)
        values = []
        for value, chart in self.pools[is_new]:
            if chart in changed_set:
                continue
            values.append(value)
            if len(values) >= cap:
                break
        values += [self.new_value(c) for c in changed if c.is_new == is_new]
        values.sort(reverse=True)
        return values[:cap]

    def rating(self, charts) -> float:
        """這組歌都推到目標分數後的總 Rating。"""
        self.evaluations += 1
        charts = list(charts)
        return Player.total_from_frames(self._frame_sum(False, charts), self._frame_sum(True, charts))


def plan_naive(ev: PlanEvaluator, candidates: list, k: int, base: float):
    """直接取「單獨推時漲最多」的前 K 首。"""
    gains = [(ev.rating([c]) - base, c) for c in candidates]
    gains.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in gains[:k]]


def plan_greedy(ev: PlanEvaluator, candidates: list, k: int, base: float):
    """貪婪法：每一輪都挑「加上它之後總 Rating 最高」的歌。"""
    chosen, remaining, current = [], list(candidates), base
    for _ in range(k):
        best, best_rating = None, current
        for c in remaining:
            r = ev.rating(chosen + [c])
            if r > best_rating:
                best, best_rating = c, r
        if best is None:  # 再推任何一首都不會漲了
            break
        chosen.append(best)
        remaining.remove(best)
        current = best_rating
    return chosen


def plan_exhaustive(ev: PlanEvaluator, candidates: list, k: int):
    """窮舉法：試遍所有 K 首的組合，回傳總 Rating 最高的那組。"""
    best, best_rating = [], -1.0
    for combo in combinations(candidates, min(k, len(candidates))):
        r = ev.rating(combo)
        if r > best_rating:
            best, best_rating = list(combo), r
    return best


def candidate_charts(ctx, table, goal_score: int, region: str, only_played: bool,
                     min_const: float) -> list:
    """候選：推到目標分數後，單獨就能讓總 Rating 上升的譜面。"""
    result = []
    for chart in table.charts:
        if chart.diff not in ("EXP", "MAS", "ULT") or chart.const < min_const:
            continue
        if not ctx.player.available(chart, region):
            continue
        current = ctx.current_score(chart)
        if current >= goal_score or (only_played and current == 0):
            continue
        if ctx.rating_if(chart, goal_score) > ctx.rating:
            result.append(chart)
    return result


def make_plans(ctx, table, k: int, goal_score: int = 1_007_500, region: str = "intl",
               only_played: bool = True, min_const: float = 0.0, exhaustive_pool: int = 15):
    """
    算出三種做法的推分計畫並比較。
    窮舉法只在「單獨漲幅前 exhaustive_pool 名」裡窮舉，否則組合數太多
    （例如 300 首選 5 首有超過 19 億種組合）。
    """
    base = ctx.rating
    candidates = candidate_charts(ctx, table, goal_score, region, only_played, min_const)
    results = {}

    def run(name, fn):
        ev = PlanEvaluator(ctx.player, goal_score)
        start = time.perf_counter()
        charts = fn(ev)
        elapsed = time.perf_counter() - start
        results[name] = {
            "charts": charts,
            "rating": ev.rating(charts) if charts else base,
            "evaluations": ev.evaluations,
            "seconds": elapsed,
            "points": sum(goal_score - ctx.current_score(c) for c in charts),
        }

    run("naive", lambda ev: plan_naive(ev, candidates, k, base))
    run("greedy", lambda ev: plan_greedy(ev, candidates, k, base))
    pool = plan_naive(PlanEvaluator(ctx.player, goal_score), candidates, exhaustive_pool, base)
    run("exhaustive", lambda ev: plan_exhaustive(ev, pool, k))
    return base, candidates, results
