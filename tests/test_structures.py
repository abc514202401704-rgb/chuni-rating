"""
測試：堆積、字典樹、推分計畫。執行方式：
    py tests/test_structures.py
"""
import random
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithms import binary_search_titles, merge_sort  # noqa: E402
from data_structures import MinHeap, Trie, top_k  # noqa: E402
from models import Chart, Player, Score  # noqa: E402
from planner import PlanEvaluator, plan_exhaustive, plan_greedy  # noqa: E402


def test_min_heap_pops_in_order():
    rng = random.Random(0)
    data = [rng.randint(-1000, 1000) for _ in range(500)]
    heap = MinHeap()
    for x in data:
        heap.push(x)
    assert [heap.pop() for _ in range(len(data))] == sorted(data)


def test_top_k_matches_stable_sort():
    """堆積取前 k 名，結果（包括同分時的順序）要和穩定排序一模一樣。"""
    rng = random.Random(1)
    for n in (0, 1, 5, 30, 31, 200, 1000):
        data = [(rng.randint(0, 50), i) for i in range(n)]  # 故意製造很多同分
        for k in (1, 20, 30, 100):
            expected = merge_sort(data, key=lambda x: x[0], reverse=True)[:k]
            assert top_k(data, k, key=lambda x: x[0]) == expected, (n, k)


def test_trie_matches_binary_search():
    titles = sorted(["alea", "alter ego", "amatsu", "birth", "oracle", "glory max", "glorious"])
    trie = Trie()
    for t in titles:
        trie.insert(t, t)
    for prefix in ("", "a", "al", "alt", "glo", "glory", "z", "oracle", "oracles"):
        assert sorted(trie.starts_with(prefix)) == binary_search_titles(titles, prefix), prefix
    assert trie.contains("birth") and not trie.contains("bir")


def _random_player(seed):
    rng = random.Random(seed)
    scores = []
    for i in range(80):
        chart = Chart(f"song{i}", "MAS", rng.choice([13.5, 14.0, 14.5, 15.0]), is_new=i % 4 == 0)
        scores.append(Score(chart, rng.randint(990_000, 1_009_000)))
    return Player("test", scores)


def test_plan_evaluator_matches_full_recompute():
    """PlanEvaluator 的快速算法，要和「真的把分數改掉再整個重算」的結果一樣。"""
    player = _random_player(2)
    ev = PlanEvaluator(player, 1_009_000)
    charts = [s.chart for s in player.scores]
    for combo in combinations(charts[:12], 2):
        changed = [Score(s.chart, max(s.score, 1_009_000)) if s.chart in combo else s for s in player.scores]
        assert ev.rating(combo) == Player("x", changed).rating


def test_greedy_never_beats_exhaustive():
    """窮舉法是最佳解，貪婪法不可能比它好；同時記錄兩者一樣的比例。"""
    same = 0
    for seed in range(20):
        player = _random_player(seed)
        cands = [s.chart for s in player.scores if s.score < 1_007_500][:12]
        for k in (2, 3):
            base = player.rating
            g = PlanEvaluator(player, 1_007_500)
            e = PlanEvaluator(player, 1_007_500)
            greedy = g.rating(plan_greedy(g, cands, k, base))
            best = e.rating(plan_exhaustive(e, cands, k))
            assert greedy <= best
            same += greedy == best
    print(f"  貪婪法和窮舉法結果相同：{same}/40")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("通過", name)
