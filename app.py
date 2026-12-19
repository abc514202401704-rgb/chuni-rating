"""
app.py — 中二節奏查分器（網頁介面）

啟動方式（在這個資料夾裡）：
    py -m streamlit run app.py
或直接雙擊 run.bat
"""
import json
from math import comb
import threading
import time

import altair as alt
import pandas as pd
import streamlit as st

import storage
import benchmark
import updater
from analysis import RatingContext, recommendations, score_to_enter_frame, target_table
from models import DIFF_NAMES, DIFFS, ConstantTable, Player
from planner import make_plans
from rating import GRADES, score_needed, single_rating

st.set_page_config(page_title="中二節奏查分器", page_icon="🎵", layout="wide")

DIFF_COLORS = {"BAS": "#3fb950", "ADV": "#e3a008", "EXP": "#f85149", "MAS": "#a371f7", "ULT": "#c9d1d9"}


# ------------------------------------------------------------
# 讀取資料（加上快取，避免每次點按鈕都重新讀 6,958 個譜面）
# ------------------------------------------------------------
@st.cache_resource(max_entries=16)
def load_table(new_songs_text: str, mtime: float, current_version: str) -> ConstantTable:
    return ConstantTable.load(storage.CONSTANTS, new_songs_text, storage.SONG_INFO, current_version)


def get_table(sample: bool) -> ConstantTable:
    text = storage.SAMPLE_NEW_SONGS.read_text(encoding="utf-8") if sample else load_new_songs()
    # 資料檔改過（修改時間變了）、新曲清單或設定改了，快取就會失效、重新讀取
    mtime = max((p.stat().st_mtime for p in (storage.SONG_INFO, storage.CONSTANTS) if p.exists()), default=0)
    return load_table(text, mtime, load_settings()["current_version"])


# ------------------------------------------------------------
# 個人資料（成績、歷史紀錄、設定、新曲清單）存在哪裡
#   自己電腦：存成 data/ 裡的檔案，下次打開還在。
#   雲端：大家共用同一台伺服器，所以改存在 st.session_state（只有自己這個分頁看得到，關掉就清除）。
# ------------------------------------------------------------
def load_user(key: str, path, default):
    if storage.CLOUD:
        return st.session_state.get(key, default)
    return storage.read_json(path, default)


def save_user(key: str, path, data):
    if storage.CLOUD:
        st.session_state[key] = data
    else:
        storage.write_json(path, data)


def load_settings() -> dict:
    return {**storage.DEFAULT_SETTINGS, **load_user("settings", storage.SETTINGS, {})}


def load_new_songs() -> str:
    if storage.CLOUD:
        return st.session_state.get("new_songs", "")
    return storage.NEW_SONGS.read_text(encoding="utf-8") if storage.NEW_SONGS.exists() else ""


def save_new_songs(text: str):
    if storage.CLOUD:
        st.session_state["new_songs"] = text
    else:
        storage.NEW_SONGS.write_text(text, encoding="utf-8")


# ------------------------------------------------------------
# 雲端版：每天自動同步一次最新的定數表和版本資料
#   有人打開網頁時，如果資料超過一天沒更新，就自動下載（大約 10 秒）。
#   伺服器重開後檔案會回到 GitHub 上的舊版，也會因為「太舊」而自動再抓一次。
# ------------------------------------------------------------
@st.cache_resource
def auto_update_state() -> dict:
    # 整台伺服器共用一份：同時有很多人打開時，只讓一個人去下載
    return {"lock": threading.Lock(), "last_try": 0.0}


def auto_update():
    state = auto_update_state()
    if not updater.is_stale():
        return
    if time.time() - state["last_try"] < 3600:  # 剛剛失敗過的話，一小時內不要再試，免得每次點按鈕都卡住
        return
    if not state["lock"].acquire(blocking=False):  # 別人正在下載
        return
    try:
        state["last_try"] = time.time()
        with st.spinner("正在同步最新的定數表（每天一次，大約 10 秒）…"):
            updater.update_all()
    except Exception as e:
        print("自動更新失敗，繼續使用原本的資料：", e)  # 只記在伺服器記錄裡，不打擾使用者
    finally:
        state["lock"].release()


if storage.CLOUD:
    auto_update()


def fmt_score(s: int | None) -> str:
    return "—" if not s or pd.isna(s) else f"{int(s):,}"


def fmt_num(fmt: str):
    """格式化數字；沒有值（沒玩過的歌）就顯示「—」。"""
    return lambda v: "—" if v is None or pd.isna(v) else fmt.format(v)


SCORE_COLUMNS = ["#", "歌名", "難度", "定數", "版本", "新曲", "分數", "評價", "FC/AJ", "單曲 Rating"]


def chart_row(i: int, chart, score) -> dict:
    """表格的一列。score 是 None 代表沒玩過。"""
    return {
        "#": i,
        "歌名": chart.title,
        "難度": chart.diff,
        "定數": chart.const,
        "版本": chart.version,
        "新曲": "✓" if chart.is_new else "",
        "分數": score.score if score else None,
        "評價": score.grade if score else "",
        "FC/AJ": score.lamp if score else "",
        "單曲 Rating": score.rating if score else None,
    }


def scores_dataframe(scores, start: int = 1) -> pd.DataFrame:
    # 指定 columns：就算沒有任何成績（例如 N20 是空的），表格也有欄位，不會出錯
    return pd.DataFrame([chart_row(i, s.chart, s) for i, s in enumerate(scores, start)],
                        columns=SCORE_COLUMNS)


def style_diff(df: pd.DataFrame):
    def color(v):
        return f"color: {DIFF_COLORS.get(v, '')}; font-weight: 600"
    formats = {"定數": fmt_num("{:.1f}"), "單曲 Rating": fmt_num("{:.2f}"), "分數": fmt_score}
    return df.style.map(color, subset=["難度"]).format(
        {k: v for k, v in formats.items() if k in df.columns})


# ------------------------------------------------------------
# 側邊欄：選擇資料來源
# ------------------------------------------------------------
st.sidebar.title("🎵 中二節奏查分器")
st.sidebar.caption("CHUNITHM 國際版 · 定數表：Mate")
if storage.CLOUD:
    st.sidebar.info("☁️ 雲端版：你上傳的成績只有你自己看得到，關掉網頁就會清除。")

source = st.sidebar.radio("資料來源", ["我的成績", "範例資料"])
use_sample = source.startswith("範例")
region_name = st.sidebar.radio("歌單", ["國際版", "日版"], horizontal=True,
                               help="國際版：只列出國際版有的歌。日版：定數表上的歌全部列出（包含國際版還沒有的）。")
region = "intl" if region_name == "國際版" else "jp"

if not use_sample:
    uploaded = st.sidebar.file_uploader("上傳書籤匯出的成績檔 (.json)", type="json")
    # Streamlit 每次操作都會重跑整個程式，上傳框也會一直記得同一個檔案；
    # 所以要記住「已經處理過的檔案」，只有換了新檔案才真的匯入。
    if uploaded is not None and st.session_state.get("imported_file_id") != uploaded.file_id:
        st.session_state["imported_file_id"] = uploaded.file_id
        try:
            data = json.load(uploaded)
            assert isinstance(data.get("scores"), list)
        except Exception:
            st.sidebar.error("這個檔案不是查分器的成績檔。")
        else:
            save_user("latest", storage.LATEST, data)
            p = Player.from_export(data, get_table(False))
            # 同一天匯入多次只保留最後一次
            history = storage.merge_history(load_user("history", storage.HISTORY, []),
                                            [{"date": p.exported_at[:10], "rating": p.rating, "note": "匯入"}])
            save_user("history", storage.HISTORY, history)
            st.sidebar.success(f"已匯入 {len(p.scores)} 筆成績")

table = get_table(use_sample)
raw = storage.read_json(storage.SAMPLE_SCORES, None) if use_sample else load_user("latest", storage.LATEST, None)

if raw is None:
    st.title("中二節奏查分器")
    st.info("還沒有成績資料。請到「📥 匯入說明」用書籤匯出成績後上傳，"
            "或在左邊切換成「範例資料」先看看。")
    player = None
else:
    player = Player.from_export(raw, table)
    ctx = RatingContext(player)

tabs = st.tabs(["📊 總覽", "📋 歌曲 / 成績", "🎯 目標分數", "💡 推分建議", "🧭 推分計畫",
                "📈 歷史走勢", "⏱️ 效能分析", "📥 匯入說明 / 設定"])

# ------------------------------------------------------------
# 1. 總覽
# ------------------------------------------------------------
with tabs[0]:
    if player:
        st.header(player.name)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rating", f"{ctx.rating:.4f}")
        c2.metric("B30 平均", f"{Player.average(ctx.best):.4f}")
        c3.metric("N20 平均", f"{Player.average(ctx.new):.4f}")
        c4.metric("成績筆數", f"{len(player.scores):,}")
        st.caption(f"資料時間：{player.exported_at.replace('T', ' ')}")

        if not any(c.is_new for c in table.charts):
            st.warning("目前沒有任何歌被判斷為新曲，所有歌都會被算進 B30，N20 會是 0。"
                       "請到「📥 匯入說明 / 設定」檢查「目前版本」或新曲清單。")
        else:
            st.caption(f"新曲（N20）判斷方式：{table.new_rule}")
        if player.unmatched:
            with st.expander(f"⚠️ 有 {len(player.unmatched)} 筆成績在定數表裡找不到（不會算進 Rating）"):
                st.dataframe(pd.DataFrame(player.unmatched), hide_index=True)
        if use_sample:
            st.caption("範例資料的分數來自 X-VERSE-X 截圖，但定數用的是 Mate 版，所以 Rating 會和截圖上的 16.7696 有一點差距。")

        left, right = st.columns(2)
        with left:
            st.subheader("BEST 30（舊曲）")
            st.dataframe(style_diff(scores_dataframe(ctx.best).drop(columns=["新曲"])),
                         hide_index=True, height=600)
        with right:
            st.subheader("NEW 20（新曲）")
            st.dataframe(style_diff(scores_dataframe(ctx.new).drop(columns=["新曲"])),
                         hide_index=True, height=600)

        st.subheader("B30 單曲 Rating 分布")
        bars = pd.DataFrame({"名次": range(1, len(ctx.best) + 1),
                             "Rating": [s.rating for s in ctx.best],
                             "歌名": [s.chart.title for s in ctx.best]})
        if not bars.empty:
            avg = Player.average(ctx.best)
            chart = alt.Chart(bars).mark_bar(color="#4c78a8").encode(
                x=alt.X("名次:O"), y=alt.Y("Rating:Q", scale=alt.Scale(zero=False)),
                tooltip=["名次", "歌名", "Rating"])
            rule = alt.Chart(pd.DataFrame({"y": [avg]})).mark_rule(color="#f85149").encode(y="y:Q")
            st.altair_chart(chart + rule, width="stretch")

# ------------------------------------------------------------
# 2. 歌曲 / 成績：可以依歌單、玩過沒、版本篩選
# ------------------------------------------------------------
with tabs[1]:
    if player:
        st.caption(f"目前歌單：{region_name}（可以在左邊切換）")
        f1, f2, f3 = st.columns([2, 2, 3])
        diffs = f1.multiselect("難度", DIFFS, default=["EXP", "MAS", "ULT"],
                               format_func=lambda d: DIFF_NAMES[d])
        played_filter = f2.radio("遊玩狀態", ["全部", "玩過", "沒玩過"], index=1, horizontal=True)
        keyword = f3.text_input("搜尋歌名")

        g1, g2, g3 = st.columns([2, 2, 3])
        age_filter = g1.radio("新舊", ["全部", "現版本（新曲）", "舊版本"], horizontal=True)
        versions = g2.multiselect("版本", list(reversed(table.versions)), placeholder="全部版本")
        grades = g3.multiselect("評價（只看玩過的）", [g for _, g in GRADES], placeholder="全部")

        const_range = st.slider("定數範圍", 1.0, 16.0, (13.0, 16.0), 0.1)
        sort_by = st.selectbox("排序", ["單曲 Rating", "定數", "分數", "版本"])

        rows = []
        for chart in table.charts:
            score = ctx.score_of.get((chart.title, chart.diff))
            if chart.diff not in diffs or not (const_range[0] <= chart.const <= const_range[1]):
                continue
            if not player.available(chart, region):
                continue
            if (played_filter == "玩過" and not score) or (played_filter == "沒玩過" and score):
                continue
            if (age_filter == "現版本（新曲）" and not chart.is_new) or (age_filter == "舊版本" and chart.is_new):
                continue
            if versions and chart.version not in versions:
                continue
            if grades and not (score and score.grade in grades):
                continue
            if keyword.casefold() not in chart.title.casefold():
                continue
            rows.append(chart_row(0, chart, score))

        df = pd.DataFrame(rows, columns=SCORE_COLUMNS)
        if not df.empty:
            if sort_by == "版本":  # 依版本先後，新的排前面
                order = {v: i for i, v in enumerate(table.versions)}
                df = df.sort_values("版本", key=lambda col: col.map(order), ascending=False)
            else:
                df = df.sort_values(sort_by, ascending=False, na_position="last")
            df["#"] = range(1, len(df) + 1)
            n_played = df["分數"].notna().sum()
            st.caption(f"共 {len(df)} 個譜面（玩過 {n_played}、沒玩過 {len(df) - n_played}）")
            st.dataframe(style_diff(df), hide_index=True, height=650, width="stretch")
        else:
            st.info("沒有符合條件的譜面。")

# ------------------------------------------------------------
# 3. 目標分數
# ------------------------------------------------------------
with tabs[2]:
    if player:
        st.write("選一首歌，看看打到各個評價時 Rating 會變多少。")
        c1, c2 = st.columns([3, 1])
        # 只列出目前歌單（國際版／日版）有的歌
        song_titles = [c.title for c in table.charts if c.diff == "BAS" and player.available(c, region)]
        title = c1.selectbox("歌名（可以直接打字搜尋）", sorted(set(song_titles)), index=None,
                             placeholder="輸入歌名…")
        if title:
            available = [d for d in DIFFS if table.find(title, d)]
            # 預設選「玩過的難度中最難的」，都沒玩過就選 MASTER
            played = [d for d in available if ctx.current_score(table.find(title, d))]
            default = played[-1] if played else ("MAS" if "MAS" in available else available[-1])
            diff = c2.selectbox("難度", available, index=available.index(default),
                                format_func=lambda d: DIFF_NAMES[d])
            chart = table.find(title, diff)
            current = ctx.current_score(chart)
            frame_name = "N20" if chart.is_new else "B30"

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("定數", f"{chart.const:.1f}")
            m2.metric("目前分數", fmt_score(current))
            m3.metric("目前單曲 Rating", f"{single_rating(chart.const, current):.2f}" if current else "—")
            if ctx.in_frame(chart):
                m4.metric(f"是否在 {frame_name}", "✅ 在框內")
            else:
                need = score_to_enter_frame(ctx, chart)
                m4.metric(f"進入 {frame_name} 需要", fmt_score(need) if need else "打滿分也進不去")

            tdf = pd.DataFrame(target_table(ctx, chart))
            st.dataframe(tdf.style.format({"需要分數": "{:,}", "單曲 Rating": "{:.2f}",
                                           "總 Rating": "{:.4f}", "總 Rating 變化": "{:+.4f}"}),
                         hide_index=True, width="stretch")

            st.subheader("自訂目標")
            want = st.number_input("想要的單曲 Rating", min_value=0.0, max_value=chart.const + 2.15,
                                   value=round(chart.const + 2.0, 2), step=0.01, format="%.2f")
            s = score_needed(chart.const, want)
            st.write(f"需要打到 **{fmt_score(s)}** 分" if s else "打滿分也達不到這個 Rating。")

# ------------------------------------------------------------
# 4. 推分建議
# ------------------------------------------------------------
with tabs[3]:
    if player:
        st.write("列出「打到目標評價後，總 Rating 會上升」的譜面，上升最多的排最前面。")
        c1, c2, c3 = st.columns(3)
        goal_name = c1.selectbox("目標評價", ["SS+", "SSS", "SSS+"], index=1)
        goal = dict((n, s) for s, n in GRADES)[goal_name]
        only_played = c2.checkbox("只看玩過的歌", value=True)
        min_const = c3.number_input("最低定數", 1.0, 16.0, 13.0, 0.1)

        st.caption(f"目前歌單：{region_name}（可以在左邊切換）")
        recs = recommendations(ctx, table, goal, only_played, min_const, region)
        if recs:
            rdf = pd.DataFrame(recs[:50])
            rdf["目前分數"] = rdf["目前分數"].map(fmt_score)
            # 已在框內的歌沒有「進框所需分數」（None）。pandas 會把 None 變成 NaN、整數變成小數，
            # 所以要用 pd.isna 判斷，再轉回整數顯示
            rdf["進框所需分數"] = rdf["進框所需分數"].map(
                lambda s: "已在框內" if pd.isna(s) else f"{int(s):,}")
            st.dataframe(style_diff(rdf).format({"打到目標後 Rating +": "+{:.4f}", "定數": "{:.1f}"}),
                         hide_index=True, width="stretch", height=650)
        else:
            st.info("目前沒有可以讓 Rating 上升的譜面，換個條件試試看。")

# ------------------------------------------------------------
# 5. 推分計畫：如果只推 K 首，推哪幾首最划算？（貪婪法 vs 窮舉法）
# ------------------------------------------------------------
with tabs[4]:
    if player:
        st.write("如果這陣子只打算推 **K 首**，推哪幾首能讓總 Rating 漲最多？"
                 "同時推好幾首時，歌和歌之間會互相搶框內的位置，所以不能直接拿「推分建議」的前 K 名。")
        c1, c2, c3, c4 = st.columns(4)
        k = c1.slider("要推幾首（K）", 1, 6, 3, key="plan_k")
        plan_goal_name = c2.selectbox("目標評價", ["SS+", "SSS", "SSS+"], index=1, key="plan_goal")
        plan_goal = dict((n, s) for s, n in GRADES)[plan_goal_name]
        plan_played = c3.checkbox("只看玩過的歌", value=True, key="plan_played")
        plan_min = c4.number_input("最低定數", 1.0, 16.0, 13.0, 0.1, key="plan_min")

        base, candidates, plans = make_plans(ctx, table, k, plan_goal, region, plan_played, plan_min)
        if not candidates:
            st.info("沒有可以讓 Rating 上升的譜面，換個條件試試看。")
        else:
            best = plans["greedy"]
            m1, m2, m3 = st.columns(3)
            m1.metric("目前 Rating", f"{base:.4f}")
            m2.metric(f"推完這 {len(best['charts'])} 首後", f"{best['rating']:.4f}",
                      f"{best['rating'] - base:+.4f}")
            m3.metric("總共要多打的分數", f"{best['points']:,}")

            st.subheader("建議推這幾首（貪婪法）")
            plan_rows = []
            for i, c in enumerate(best["charts"], 1):
                cur = ctx.current_score(c)
                plan_rows.append({"順序": i, "歌名": c.title, "難度": c.diff, "定數": c.const,
                                  "目前分數": fmt_score(cur), "目標分數": f"{plan_goal:,}",
                                  "還差": f"{plan_goal - cur:,}"})
            st.dataframe(style_diff(pd.DataFrame(plan_rows)).format({"定數": "{:.1f}"}),
                         hide_index=True, width="stretch")

            st.subheader("三種做法比較")
            names = {"naive": "直接取前 K 名", "greedy": "貪婪法", "exhaustive": "窮舉法（前 15 名候選）"}
            cmp_rows = [{"做法": names[n], "推完後 Rating": r["rating"], "漲幅": r["rating"] - base,
                         "試算次數": r["evaluations"], "花費時間（毫秒）": r["seconds"] * 1000,
                         "選到的歌": "、".join(c.title for c in r["charts"])}
                        for n, r in plans.items()]
            st.dataframe(pd.DataFrame(cmp_rows).style.format({
                "推完後 Rating": "{:.4f}", "漲幅": "{:+.4f}", "花費時間（毫秒）": "{:.1f}"}),
                hide_index=True, width="stretch")
            st.caption(f"候選譜面共 {len(candidates)} 個。直接取前 K 名最快，但沒考慮歌和歌互相搶位置；"
                       "窮舉法保證最好，但組合數是 C(M, K)，M 一大就算不完"
                       f"（例如 {len(candidates)} 個選 {k} 個有 {comb(len(candidates), k):,} 種組合）；"
                       "貪婪法每輪重算一次，在實測中都和窮舉法一樣好。")

# ------------------------------------------------------------
# 6. 歷史走勢
# ------------------------------------------------------------
with tabs[5]:
    if use_sample:
        history = storage.read_json(storage.SAMPLE_HISTORY, [])
    else:
        history = load_user("history", storage.HISTORY, [])
    if storage.CLOUD and not use_sample:
        # 雲端不會幫忙保存，讓使用者自己下載紀錄檔，下次再上傳回來
        st.caption("雲端版不會幫你保存歷史紀錄，關掉網頁就會消失。想留著走勢圖，"
                   "請先下載紀錄檔；下次打開時先上傳它，再上傳新的成績。")
        c1, c2 = st.columns(2)
        c1.download_button("💾 下載歷史紀錄", json.dumps(history, ensure_ascii=False, indent=1),
                           file_name="chuni_history.json", mime="application/json", disabled=not history)
        restore = c2.file_uploader("上傳之前下載的歷史紀錄", type="json", key="history_upload")
        if restore is not None and st.session_state.get("history_file_id") != restore.file_id:
            st.session_state["history_file_id"] = restore.file_id
            try:
                old = json.load(restore)
                assert isinstance(old, list) and all("date" in h and "rating" in h for h in old)
            except Exception:
                c2.error("這個檔案不是歷史紀錄檔。")
            else:
                save_user("history", storage.HISTORY, storage.merge_history(old, history))
                st.rerun()
    if len(history) < 1:
        st.info("每次匯入成績都會記錄當天的 Rating，匯入兩次以上就會出現走勢圖。")
    else:
        hdf = pd.DataFrame(history)
        hdf["date"] = pd.to_datetime(hdf["date"])
        table_df = hdf.assign(date=hdf["date"].dt.strftime("%Y-%m-%d"))
        line = alt.Chart(hdf).mark_line(point=True, color="#a371f7").encode(
            x=alt.X("date:T", title="日期"),
            y=alt.Y("rating:Q", title="Rating", scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("date:T", title="日期"), alt.Tooltip("rating:Q", title="Rating", format=".4f")])
        st.altair_chart(line, width="stretch")
        st.dataframe(table_df.rename(columns={"date": "日期", "rating": "Rating", "note": "備註"}),
                     hide_index=True)

# ------------------------------------------------------------
# 7. 效能分析：實際量測不同資料結構與演算法
# ------------------------------------------------------------
with tabs[6]:
    st.write("實際量測程式裡用到的資料結構與演算法，並和其他做法比較。按下按鈕開始（約 1 秒）。")
    if st.button("▶️ 開始量測"):
        st.session_state["bench"] = {
            "cmp": benchmark.count_comparisons(),
            "time": benchmark.bench_top_k(),
            "prefix": benchmark.bench_prefix_by_length(table.sorted_keys),
            "exact": benchmark.bench_exact_lookup(table.sorted_keys),
        }
    bench = st.session_state.get("bench")
    if bench:
        def line_chart(rows, y, title, log=False):
            df = pd.DataFrame(rows)
            scale = alt.Scale(type="log") if log else alt.Scale()
            x_field = "n:Q" if "n" in df else "字數:O"
            return alt.Chart(df, title=title).mark_line(point=True).encode(
                x=alt.X(x_field), y=alt.Y(f"{y}:Q", scale=scale),
                color=alt.Color("方法:N", scale=alt.Scale(range=["#4c9aff", "#f2994a", "#3fb950"])),
                tooltip=list(df.columns))

        st.subheader("① 挑出 B30：排序 vs 最小堆積")
        a, b = st.columns(2)
        a.altair_chart(line_chart(bench["cmp"], "比較次數", "比較次數（只跟演算法有關）"), width="stretch")
        b.altair_chart(line_chart(bench["time"], "毫秒", "實際時間（毫秒，對數刻度）", log=True), width="stretch")
        st.caption("比較次數：合併排序和內建 sorted 的線幾乎重疊（都是 O(n log n)）；堆積只要 O(n log k)，資料越多差距越大。實際時間：Python 內建 sorted 是用 C 寫的，"
                   "所以雖然比較次數差不多，卻比我們自己用 Python 寫的快很多。")

        st.subheader("② 用歌名開頭找歌：二分搜尋 vs 字典樹")
        st.altair_chart(line_chart(bench["prefix"], "每次查詢（微秒）", "搜尋字串長度 vs 每次查詢時間"),
                        width="stretch")
        st.caption("字典樹要走完整棵子樹，只打 1～2 個字時子樹很大，所以比較慢；"
                   "在我們 1,700 首歌的規模下，二分搜尋都比較快，所以程式裡採用二分搜尋。")

        st.subheader("③ 用完整歌名查譜面：串列 vs 字典（雜湊表）")
        st.dataframe(pd.DataFrame(bench["exact"]).style.format({"每次查詢（微秒）": "{:.2f}"}),
                     hide_index=True)

# ------------------------------------------------------------
# 8. 匯入說明 / 設定
# ------------------------------------------------------------
with tabs[7]:
    st.subheader("怎麼匯出成績")
    st.markdown("""
1. 複製下面這一長串程式碼。
2. 在瀏覽器新增一個書籤（名稱隨意，例如「中二匯出」），把**網址**改成剛剛複製的內容。
3. 登入 [CHUNITHM-NET 國際版](https://chunithm-net-eng.com/mobile/)，在那個頁面上點這個書籤。
4. 等它跑完（大約 10 秒），會下載一個 `chuni_scores_日期.json`。
5. 回到這裡，左邊選「我的成績」，上傳那個檔案。

讀取成績頁可能需要訂閱 CHUNITHM-NET 的 Standard Course。
""")
    st.code(storage.bookmarklet_url(), language=None, wrap_lines=True, height=160)

    st.subheader("目前版本（決定哪些歌算進 N20）")
    settings = load_settings()
    if table.versions:
        versions_new_first = list(reversed(table.versions))
        cur = settings["current_version"]
        picked = st.selectbox("國際版目前的版本", versions_new_first,
                              index=versions_new_first.index(cur) if cur in versions_new_first else 0)
        st.caption("這個版本加入的歌會被當成新曲。下面的新曲清單有填的話，以清單為準。")
        if picked != cur:
            save_user("settings", storage.SETTINGS, {**settings, "current_version": picked})
            st.rerun()
    else:
        st.warning("找不到 data/song_info.json，請執行 `py tools/build_song_info.py`。")

    st.subheader("新曲清單（選填，用來修正）")
    st.caption("國際版的新曲範圍和日版不一樣時才需要填。一行一首歌名，要和定數表上的歌名一樣。"
               "# 開頭的行是註解。只要有填任何一首，就會改用這份清單，不看上面的版本。")
    edited = st.text_area("新曲清單", load_new_songs(), height=200)
    if st.button("儲存新曲清單"):
        save_new_songs(edited)
        st.rerun()  # 新曲清單是快取的一部分，重跑一次就會用新清單算

    st.subheader("歌曲資料（定數表、版本）")
    st.write(f"目前載入 {len(table.charts):,} 個譜面。上次更新：{updater.last_updated_text()}")
    if storage.CLOUD:
        st.caption("雲端版每天會自動同步一次最新資料，也可以按下面的按鈕立刻更新（所有使用者都會用到新資料）。")
    else:
        st.caption("查分器平常只讀電腦裡的檔案，不會自己上網。按下面的按鈕才會下載最新資料。")
    st.caption("定數表來自 chunisupport（constant-table 用的同一份），"
               "版本與國際版收錄來自 [otoge-db](https://github.com/zvuc/otoge-db)。"
               "國際版歌單會優先使用書籤從官網抓到的歌單，比 otoge-db 更準。")
    if st.button("🔄 更新歌曲資料（需要網路）"):
        with st.spinner("下載中，大約 10 秒…"):
            try:
                summary = updater.update_all()
            except Exception as e:
                st.error(f"更新失敗，繼續使用原本的資料。原因：{e}")
            else:
                load_table.clear()  # 只清定數表的快取（自動更新的狀態要留著）
                st.session_state["update_summary"] = summary
                st.rerun()  # 重新整理，讓新資料生效

    summary = st.session_state.pop("update_summary", None)
    if summary:
        st.success(f"更新完成：{summary['charts']:,} 個譜面、{summary['songs']:,} 首歌，"
                   f"最新版本 {summary['latest_version']}。"
                   f"新增 {len(summary['added'])} 個譜面、移除 {len(summary['removed'])} 個、"
                   f"定數變動 {len(summary['changed'])} 個。")
        if summary["changed"]:
            st.dataframe(pd.DataFrame(summary["changed"], columns=["歌名", "難度", "舊定數", "新定數"]),
                         hide_index=True)
        if summary["added"]:
            with st.expander(f"新增的 {len(summary['added'])} 個譜面"):
                st.dataframe(pd.DataFrame(summary["added"], columns=["歌名", "難度"]), hide_index=True)
