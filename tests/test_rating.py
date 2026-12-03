"""
測試：用真實玩家的截圖驗證公式。執行方式：
    py -m pytest tests
（沒有 pytest 也可以：py tests/test_rating.py）
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithms import binary_search_titles, merge_sort  # noqa: E402
from models import Chart, ConstantTable, Player, Score, normalize  # noqa: E402
from rating import grade, score_needed, single_rating  # noqa: E402

# 截圖 (2026/10/19) 上的單曲 Rating：(定數, 分數, 截圖上的單曲 Rating)
SCREENSHOT = [
    (15.1, 1007576, 17.10), (15.0, 1007804, 17.03), (14.9, 1007882, 16.93),
    (14.9, 1007286, 16.85), (14.8, 1008040, 16.85), (15.0, 1006665, 16.83),
    (14.8, 1007908, 16.84), (14.9, 1006957, 16.79), (15.0, 1006021, 16.70),
    (14.9, 1006470, 16.69), (15.2, 1005685, 16.83), (14.6, 1009303, 16.75),
    (15.1, 1004016, 16.50), (15.5, 999251, 16.47), (14.4, 1009077, 16.55),
    (14.8, 1008791, 16.92), (15.0, 1006121, 16.72),
]


def test_single_rating_matches_screenshot():
    for const, score, expected in SCREENSHOT:
        assert single_rating(const, score) == expected, (const, score)


def test_total_rating_matches_screenshot():
    """用截圖上的定數重算 50 個譜面，總 Rating 應該是 16.7696。"""
    data = json.loads((ROOT / "data" / "sample_scores.json").read_text(encoding="utf-8"))
    new_titles = (ROOT / "data" / "sample_new_songs.txt").read_text(encoding="utf-8")
    scores = []
    for row in data["scores"]:
        is_new = row["title"] in new_titles
        chart = Chart(row["title"], row["diff"], row["screenshot_const"], is_new)
        scores.append(Score(chart, row["score"]))
    player = Player("test", scores)
    assert len(player.best_frame()) == 30
    assert len(player.new_frame()) == 20
    assert Player.average(player.best_frame()) == 16.7933
    assert Player.average(player.new_frame()) == 16.734
    assert player.rating == 16.7696


def test_grade():
    assert grade(1_009_000) == "SSS+"
    assert grade(1_007_500) == "SSS"
    assert grade(1_007_499) == "SS+"
    assert grade(999_251) == "S+"


def test_score_needed_is_minimum():
    for const in (13.0, 14.8, 15.5):
        for target in (const, const + 1.0, const + 2.0, const + 2.15):
            s = score_needed(const, target)
            assert single_rating(const, s) >= round(target, 2)
            assert single_rating(const, s - 1) < round(target, 2)
    assert score_needed(14.0, 16.2) is None  # 打滿分也只有 16.15


def test_merge_sort_matches_sorted():
    import random
    data = [random.randint(0, 1000) for _ in range(500)]
    assert merge_sort(data) == sorted(data)
    assert merge_sort(data, reverse=True) == sorted(data, reverse=True)


def test_binary_search_titles():
    titles = sorted(["alea", "alter ego", "amatsu", "birth", "oracle"])
    assert binary_search_titles(titles, "al") == ["alea", "alter ego"]
    assert binary_search_titles(titles, "zzz") == []


def test_find_truncated_title():
    """官網歌名被截斷時，用開頭找到唯一的歌；有兩首以上開頭相同就不猜。"""
    table = ConstantTable([Chart("Parousia", "MAS", 15.1), Chart("Alea jacta est!", "MAS", 14.5),
                           Chart("Alter Ego", "MAS", 14.0)])
    assert table.find("Parou", "MAS").title == "Parousia"
    assert table.find("Al", "MAS") is None
    assert table.find("Alea", "EXP") is None


def test_songs_filter():
    """匯出檔有國際版歌單時，日版才有的歌會被排除；沒有歌單就不過濾。"""
    table = ConstantTable([Chart("Parousia", "BAS", 3.0), Chart("Parousia", "MAS", 15.1),
                           Chart("JP Only", "BAS", 3.0), Chart("JP Only", "MAS", 15.0)])
    data = {"scores": [{"title": "Parousia", "diff": "MAS", "score": 1007576}],
            "songs": ["Parousia"]}
    p = Player.from_export(data, table)
    assert p.has_song(table.find("Parousia", "MAS"))
    assert not p.has_song(table.find("JP Only", "MAS"))
    old = Player.from_export({"scores": data["scores"]}, table)
    assert old.has_song(table.find("JP Only", "MAS"))


def test_region_and_version():
    """國際版／日版歌單、版本與新曲判斷（用真正的資料檔）。"""
    import storage
    table = ConstantTable.load(storage.CONSTANTS, None, storage.SONG_INFO, "Mate")
    assert table.versions[0] == "無印" and table.versions[-1] == "Mate"
    parousia = table.find("Parousia", "MAS")
    assert parousia.version and not parousia.is_new
    mate = [c for c in table.charts if c.version == "Mate"]
    assert mate and all(c.is_new for c in mate)
    assert all(c.version == "Mate" for c in table.charts if c.is_new)
    # 沒有官網歌單時，國際版用 otoge-db 的紀錄；日版全部列出
    p = Player("test", [])
    jp_only = next(c for c in table.charts if not c.intl)
    assert not p.available(jp_only, "intl") and p.available(jp_only, "jp")
    # 有官網歌單時以歌單為準（就算 otoge-db 說國際版沒有）
    p.songs = {normalize(jp_only.title)}
    assert p.available(jp_only, "intl") and not p.available(parousia, "intl")


def test_new_songs_text_and_history():
    """新曲清單用文字傳入（雲端版存在瀏覽器分頁裡）；歷史紀錄合併時同一天以新的為準。"""
    import storage
    table = ConstantTable.load(storage.CONSTANTS, "# 註解\nParousia\n", storage.SONG_INFO, "Mate")
    assert table.find("Parousia", "MAS").is_new
    assert sum(c.is_new for c in table.charts) == sum(c.title == "Parousia" for c in table.charts)
    h = storage.merge_history([{"date": "2026-11-01", "rating": 16.0}, {"date": "2026-11-05", "rating": 16.1}],
                              [{"date": "2026-11-05", "rating": 16.2}, {"date": "2026-11-03", "rating": 16.05}])
    assert [x["date"] for x in h] == ["2026-11-01", "2026-11-03", "2026-11-05"] and h[-1]["rating"] == 16.2


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("通過", name)
