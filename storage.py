"""
storage.py — 讀寫資料檔（最近一次匯入的成績、Rating 歷史紀錄、新曲清單）
"""
import json
import os
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

# 是不是跑在雲端（Streamlit Community Cloud）？
# 雲端會把程式放在 /mount/src/ 底下；也可以設定環境變數 CHUNI_CLOUD=1 在自己電腦模擬雲端模式。
# 雲端是大家共用同一台伺服器，所以個人資料（成績、歷史、設定）不存檔案，只存在各自的瀏覽器分頁裡。
CLOUD = os.environ.get("CHUNI_CLOUD") == "1" or ROOT.as_posix().startswith("/mount/src/")

CONSTANTS = DATA / "constants.json"
NEW_SONGS = DATA / "new_songs.txt"
SONG_INFO = DATA / "song_info.json"   # 每首歌的版本、國際版有沒有（tools/build_song_info.py 產生）
SETTINGS = DATA / "settings.json"     # 使用者設定（目前版本）

DEFAULT_SETTINGS = {"current_version": "Mate"}
LATEST = DATA / "latest_scores.json"
HISTORY = DATA / "history.json"

SAMPLE_SCORES = DATA / "sample_scores.json"
SAMPLE_NEW_SONGS = DATA / "sample_new_songs.txt"
SAMPLE_HISTORY = DATA / "sample_history.json"

BOOKMARKLET_JS = ROOT / "bookmarklet" / "chuni_export.js"


def read_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def merge_history(old: list[dict], new: list[dict]) -> list[dict]:
    """合併兩份 Rating 歷史紀錄；同一天有兩筆時，以 new 的為準。依日期排序。"""
    by_date = {h["date"]: h for h in old}
    for h in new:
        by_date[h["date"]] = h
    return sorted(by_date.values(), key=lambda h: h["date"])


def bookmarklet_url() -> str:
    """把書籤程式轉成可以貼進「書籤網址」的 javascript: 連結。"""
    lines = []
    for line in BOOKMARKLET_JS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue  # 拿掉空行和註解，讓連結短一點
        line = re.sub(r"\s+//\s.*$", "", line)  # 拿掉行尾註解（網址的 // 前面沒有空白，不受影響）
        lines.append(line)
    code = "\n".join(lines)
    return "javascript:" + urllib.parse.quote(code, safe="():;,/'=!*~+[]{}<>|&.?$")
