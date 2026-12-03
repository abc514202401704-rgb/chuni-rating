"""
build_song_info.py — 只更新「版本資料」data/song_info.json（來源：otoge-db）

    py tools/build_song_info.py                    從網路下載
    py tools/build_song_info.py 路徑/music-ex.json  用已經下載好的檔案

要同時更新定數表和版本資料，用網頁設定頁的「更新歌曲資料」按鈕，或
    py tools/build_constants.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage  # noqa: E402
import updater  # noqa: E402


def main():
    if len(sys.argv) > 1:
        rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        print("下載中：", updater.SONG_INFO_URL)
        rows = updater.fetch_json(updater.SONG_INFO_URL)
    info = updater.build_song_info(rows)
    storage.write_json(storage.SONG_INFO, info)
    intl = sum(s["intl"] for s in info["songs"].values())
    print(f"完成：{len(info['songs'])} 首歌（國際版 {intl} 首）→ {storage.SONG_INFO}")
    print("版本順序：", "、".join(info["versions"]))


if __name__ == "__main__":
    main()
