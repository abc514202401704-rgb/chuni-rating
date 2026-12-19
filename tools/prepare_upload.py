"""
prepare_upload.py — 整理出一個「可以直接拖進 GitHub 網頁上傳」的資料夾

    py tools/prepare_upload.py

會產生 github_upload/ 資料夾，裡面只有查分器需要的檔案，
不包含個人資料（你的成績、歷史紀錄、設定）和 Python 暫存檔。
（GitHub 網頁上傳不會看 .gitignore，所以要先整理好再拖。）
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "github_upload"

# 要放上去的東西（資料夾會整個複製）
INCLUDE = [
    "app.py", "models.py", "rating.py", "algorithms.py", "analysis.py", "storage.py", "updater.py",
    "data_structures.py", "planner.py", "benchmark.py",
    "requirements.txt", "README.md", "DEPLOY.md", "run.bat", ".gitignore",
    ".streamlit", "bookmarklet", "data", "tests", "tools",
]
# 不要放上去的東西
EXCLUDE_NAMES = {"__pycache__", "latest_scores.json", "history.json", "settings.json"}


def ignore(_dir, names):
    return [n for n in names if n in EXCLUDE_NAMES or n.endswith(".pyc")]


def main():
    # 清空舊的內容（只刪裡面的東西，資料夾本身留著，這樣就算檔案總管開著這個資料夾也不會失敗）
    OUT.mkdir(exist_ok=True)
    for old in OUT.iterdir():
        if old.is_dir():
            shutil.rmtree(old)
        else:
            old.unlink()
    for name in INCLUDE:
        src = ROOT / name
        if src.is_dir():
            shutil.copytree(src, OUT / name, ignore=ignore)
        elif src.exists():
            shutil.copy2(src, OUT / name)
    files = [p for p in OUT.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print(f"完成：{len(files)} 個檔案，共 {size / 1024 / 1024:.1f} MB → {OUT}")
    print("把這個資料夾「裡面的所有東西」拖進 GitHub 的上傳頁面（不是拖整個資料夾）。")


if __name__ == "__main__":
    main()
