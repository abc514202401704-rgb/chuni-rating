"""
build_constants.py — 更新定數表 data/constants.json 和版本資料 data/song_info.json

    py tools/build_constants.py
        從網路下載最新資料（和網頁設定頁的「更新歌曲資料」按鈕一樣）

    py tools/build_constants.py 路徑/chunithm.html
        舊的做法：從 constant-table 專案的定數表網頁 (docs/chunithm.html) 解析出定數。
        沒有網路、但手邊有那個網頁檔時可以用。
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage  # noqa: E402
import updater  # noqa: E402

DIFF_CODES = {"bas": "BAS", "adv": "ADV", "exp": "EXP", "mas": "MAS", "ult": "ULT"}

PATTERN = re.compile(
    r'<div class="levconst"><span>([\d.]+)</span>'           # 定數的標題格
    r'|<img src="[^"]*/([0-9a-f]+)\.webp" class="(\w+)"[^>]*>'  # 歌曲封面 + 難度
    r'<div class="titleblock"><span>(.*?)</span>'             # 歌名
)


def parse_html(html_text: str) -> list[dict]:
    body = html_text[html_text.index('id="outfield"'):]
    rows, const = [], None
    for m in PATTERN.finditer(body):
        if m.group(1):
            const = float(m.group(1))
        else:
            diff = DIFF_CODES.get(m.group(3))
            if diff and const is not None:
                rows.append({
                    "title": html.unescape(m.group(4)),
                    "diff": diff,
                    "const": const,
                    "jacket": m.group(2),
                })
    return rows


def main():
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
        rows = parse_html(src.read_text(encoding="utf-8-sig"))
        storage.write_json(storage.CONSTANTS, rows)
        print(f"完成：{len(rows)} 個譜面 → {storage.CONSTANTS}")
        return

    print("下載中…")
    s = updater.update_all()
    print(f"完成：定數表 {s['charts']} 個譜面、版本資料 {s['songs']} 首歌（最新版本 {s['latest_version']}）")
    print(f"新增 {len(s['added'])} 個譜面、移除 {len(s['removed'])} 個、定數變動 {len(s['changed'])} 個")
    for title, diff, old, new in s["changed"]:
        print(f"  {title} [{diff}] {old} → {new}")


if __name__ == "__main__":
    main()
