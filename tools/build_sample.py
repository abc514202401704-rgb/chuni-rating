"""
build_sample.py — 用一位玩家在 2026/10/19 (X-VERSE-X) 的截圖做出範例資料，
讓官網連不上時也能展示。

每首歌的難度是用「截圖上的定數」去定數表裡找最接近的難度判斷出來的。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# (歌名或歌名開頭, 截圖上的定數, 分數, FC/AJ)
BEST30 = [
    ("Parousia", 15.1, 1007576, "FC"),
    ("Blackmagik Blazing", 15.0, 1007804, ""),
    ("旅星に渇く", 14.9, 1007882, ""),
    ("ヒュブリスの頂に聳えるのは", 14.9, 1007286, ""),
    ("Paqqin", 14.8, 1008040, ""),
    ("χρόνος", 14.8, 1007908, "FC"),
    ("Synthesis.", 15.0, 1006665, ""),
    ("Cult future", 15.0, 1006671, ""),
    ("Crimson Phoenix", 14.8, 1007781, ""),
    ("Alea jacta est!", 14.8, 1007633, ""),
    ("Oracle", 14.8, 1007647, ""),
    ("ずんずんサファリ", 14.8, 1007652, ""),
    ("腐れ外道とチョコレゐト", 14.8, 1007666, ""),
    ("初音天地開闢神話", 14.8, 1007668, ""),
    ("DEvourER", 14.8, 1007588, ""),
    ("Stargazing Dreamer", 14.9, 1006957, ""),
    ("最終鬼畜妹フランドール・S (Chroma Remix)", 15.0, 1006386, ""),
    ("雷切", 14.9, 1006828, "FC"),
    ("渦状銀河のシンフォニエッタ", 15.0, 1006258, ""),
    ("エータ・ベータ・イータ", 14.8, 1007153, ""),
    ("ouroboros", 14.8, 1007171, ""),
    ("deadeye", 14.7, 1007894, ""),
    ("創 -汝ら新世界へ歩む者なり-", 14.8, 1007145, ""),
    ("Nhelv", 14.7, 1007675, ""),
    ("MARENOL", 15.0, 1006021, ""),
    ("Last Celebration", 14.7, 1007500, ""),
    ("〚盲従〛", 14.7, 1007543, ""),
    ("Galaxy Blaster", 14.7, 1007560, ""),
    ("Titania", 14.9, 1006470, ""),
    ("Malleus Maleficarum", 14.8, 1006983, ""),
]
CURRENT20 = [
    ("THE TRiANGLE", 15.0, 1007763, ""),
    ("ALTER EGO", 15.0, 1007458, ""),
    ("愛と煩悩と輪廻と常", 15.0, 1007195, ""),
    ("glory MAX -to the MAXimum-", 14.8, 1008791, "FC"),
    ("All Over Again", 14.8, 1008531, ""),
    ("Re:Still", 15.0, 1006986, ""),
    ("Marigold", 15.2, 1005685, "FC"),
    ("Melodiniq", 14.9, 1006919, ""),
    ("Reverie ft. xia", 14.7, 1008395, "FC"),
    ("MORNINGLOOM", 14.6, 1009303, ""),
    ("Ré:Ré", 15.0, 1006121, ""),
    ("当たり前田の小野美", 14.8, 1007131, ""),
    ("BIRTH", 14.7, 1007618, ""),
    ("聖者の息吹", 14.5, 1008933, "FC"),
    ("キャンディークッキー", 14.5, 1008076, ""),
    ("☆をつなぐシュトラ", 14.4, 1009077, ""),
    ("Amatsu", 14.5, 1007711, ""),
    ("μ3", 14.4, 1008641, ""),
    ("ARAIS", 15.1, 1004016, ""),
    ("月葬", 15.5, 999251, ""),
]


def main():
    import sys
    sys.path.insert(0, str(ROOT))
    from models import normalize

    charts = json.loads((DATA / "constants.json").read_text(encoding="utf-8"))
    scores, new_titles, problems = [], [], []
    for group, is_new in ((BEST30, False), (CURRENT20, True)):
        for prefix, shown_const, score, lamp in group:
            key = normalize(prefix)
            exact = [c for c in charts if normalize(c["title"]) == key]
            matches = exact or [c for c in charts if normalize(c["title"]).startswith(key)]
            titles = {c["title"] for c in matches}
            if len(titles) != 1:
                problems.append((prefix, sorted(titles)[:5]))
                continue
            best = min(matches, key=lambda c: (abs(c["const"] - shown_const), c["diff"] != "MAS"))
            scores.append({"title": best["title"], "diff": best["diff"], "score": score,
                           "lamp": lamp, "screenshot_const": shown_const})
            if is_new:
                new_titles.append(best["title"])

    export = {
        "player": "範例玩家",
        "exported_at": "2026-10-19T13:56:06",
        "source": "sample (screenshot, X-VERSE-X)",
        "scores": scores,
    }
    (DATA / "sample_scores.json").write_text(json.dumps(export, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "sample_new_songs.txt").write_text(
        "# 範例資料用的新曲清單（X-VERSE-X 版本時的新曲框）\n" + "\n".join(new_titles) + "\n", encoding="utf-8")
    history = [
        {"date": "2026-09-10", "rating": 16.66, "note": "截圖"},
        {"date": "2026-10-19", "rating": 16.7696, "note": "截圖"},
    ]
    (DATA / "sample_history.json").write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"範例成績 {len(scores)} 筆")
    for p in problems:
        print("對不到：", p)


if __name__ == "__main__":
    main()
