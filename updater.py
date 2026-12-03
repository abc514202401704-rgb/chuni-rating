"""
updater.py — 從網路下載最新的歌曲資料（設定頁的「更新歌曲資料」按鈕、tools/ 裡的工具都用這裡）

兩份資料：
  定數表      chunisupport（constant-table 專案每天自動產生定數表網頁，用的也是這份）
  版本資料    otoge-db（每首歌是哪個版本加入的、國際版有沒有）

兩份都下載成功、內容檢查沒問題，才會覆蓋本機檔案；
任何一步失敗都不會動到原本的資料，查分器可以繼續用舊的。
"""
import json
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

import storage

CONSTANTS_URL = "https://static.chunisupport.net/compat/reiwa/1/chunithm_record/original.json"
SONG_INFO_URL = "https://raw.githubusercontent.com/zvuc/otoge-db/master/chunithm/data/music-ex.json"

DIFFS = {"BAS", "ADV", "EXP", "MAS", "ULT"}


def normalize(title: str) -> str:
    """和 models.py 的 normalize 一樣：全形半形、大小寫、空白都不影響。"""
    t = unicodedata.normalize("NFKC", title).casefold()
    return "".join(t.split())


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "chuni-rating-student-project"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8-sig"))


# ---------- 定數表 ----------
def build_constants(rows: list[dict]) -> list[dict]:
    """只留下查分器需要的欄位，並檢查格式。"""
    out = []
    for r in rows:
        if r.get("diff") not in DIFFS or not r.get("title"):
            continue
        out.append({
            "title": str(r["title"]),
            "diff": r["diff"],
            "const": round(float(r["const"]), 1),
            "jacket": str(r.get("img", "")),
            "idx": str(r.get("idx", "")),             # 官方的歌曲編號
            "unknown": bool(r.get("unknown", 0)),     # 定數還沒確定（暫定值）
        })
    return out


# ---------- 版本資料 ----------
def build_song_info(rows: list[dict]) -> dict:
    songs, first_date = {}, {}
    for r in rows:
        if not r.get("lev_mas"):  # WORLD'S END 沒有一般難度，不算 Rating，跳過
            continue
        version = r.get("version", "")
        date = r.get("date_added", "")
        if version and date:
            first_date[version] = min(first_date.get(version, date), date)
        key = normalize(r["title"])
        if key in songs:  # 同名歌（例如兩首 flower）只留第一首
            continue
        songs[key] = {
            "version": version,
            "intl": r.get("intl") == "1",
            "date_added": date,
            "date_intl_added": r.get("date_intl_added", ""),
        }
    versions = sorted(first_date, key=first_date.get)  # 依版本第一首歌的日期排出先後
    return {"source": SONG_INFO_URL, "versions": versions, "songs": songs}


# ---------- 比較新舊資料，告訴使用者改了什麼 ----------
def diff_constants(old: list[dict], new: list[dict]) -> dict:
    old_map = {(r["title"], r["diff"]): r["const"] for r in old}
    new_map = {(r["title"], r["diff"]): r["const"] for r in new}
    changed = [(k[0], k[1], old_map[k], new_map[k])
               for k in new_map if k in old_map and old_map[k] != new_map[k]]
    added = [k for k in new_map if k not in old_map]
    removed = [k for k in old_map if k not in new_map]
    return {"added": added, "removed": removed, "changed": changed}


def update_all() -> dict:
    """下載兩份資料、檢查、寫檔，回傳更新摘要。失敗時丟出例外，本機檔案不會被改動。"""
    constants = build_constants(fetch_json(CONSTANTS_URL))
    song_info = build_song_info(fetch_json(SONG_INFO_URL))

    # 簡單檢查：資料量太少代表下載到的東西不對，不要覆蓋
    if len(constants) < 1000:
        raise ValueError(f"定數表只有 {len(constants)} 筆，看起來不正常")
    if len(song_info["songs"]) < 500:
        raise ValueError(f"版本資料只有 {len(song_info['songs'])} 首，看起來不正常")

    old = storage.read_json(storage.CONSTANTS, [])
    summary = diff_constants(old, constants)
    # 記錄時區，雲端伺服器（UTC）和台灣的電腦算出來的時間才不會差 8 小時
    song_info["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")

    storage.write_json(storage.CONSTANTS, constants)
    storage.write_json(storage.SONG_INFO, song_info)
    summary["charts"] = len(constants)
    summary["songs"] = len(song_info["songs"])
    summary["latest_version"] = song_info["versions"][-1] if song_info["versions"] else ""
    return summary


# ---------- 上次更新是什麼時候 ----------
TAIWAN = timezone(timedelta(hours=8))


def last_updated() -> datetime | None:
    """讀 song_info.json 裡的更新時間；沒有就回傳 None。"""
    ts = storage.read_json(storage.SONG_INFO, {}).get("updated_at")
    if not ts:
        return None
    t = datetime.fromisoformat(ts)
    # 舊檔案沒記時區：那些都是在台灣的電腦上產生的，當成台灣時間
    # （不能用「這台電腦的時區」，雲端伺服器是 UTC，會差 8 小時）
    return t if t.tzinfo else t.replace(tzinfo=TAIWAN)


def last_updated_text() -> str:
    t = last_updated()
    return t.astimezone(TAIWAN).strftime("%Y-%m-%d %H:%M（台灣時間）") if t else "還沒更新過"


def is_stale(max_age: timedelta = timedelta(days=1)) -> bool:
    """資料是不是超過 max_age 沒更新了。"""
    t = last_updated()
    return t is None or datetime.now(timezone.utc) - t > max_age
