# -*- coding: utf-8 -*-
"""巴西、以色列：本制度單一選區勝者的色塊示意地圖（不精確）。

    python 巴以.py .. ..

直接呼叫兩國正式 生態模型.py 的切區與 top-3 孔多賽結果，並斷言各黨單一席次總數與模型完全一致。
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import figure as _figure, load_model  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load(folder, name, modname):
    return load_model(D, folder, name, modname)


def figure(title, pts, polys, xlim, ylim, xscale, colors, inset, note, path,
           step=0.25, legend_loc="upper right", figsize=(9.5, 10)):
    return _figure(title, pts, polys, xlim, ylim, 0.0, colors, inset, note, path,
                   step=step, legend_loc=legend_loc, figsize=figsize, xscale=xscale,
                   main_res=(900, 1000), inset_res=(550, 450))


# ---------------- 巴西 ----------------
BR = [
    (4.30, -51.55), (1.50, -49.90), (-0.20, -48.50), (-1.40, -45.50), (-2.80, -41.70),
    (-3.75, -38.50), (-5.20, -35.40), (-7.10, -34.80), (-9.70, -35.70), (-13.00, -38.50),
    (-17.80, -39.20), (-21.20, -40.95), (-22.95, -42.00), (-23.00, -43.20), (-24.00, -46.30),
    (-25.50, -48.50), (-28.50, -48.80), (-32.10, -52.10), (-33.70, -53.40), (-30.20, -57.60),
    (-27.20, -53.90), (-25.50, -54.60), (-22.20, -57.90), (-19.50, -57.90), (-16.20, -60.20),
    (-13.50, -60.50), (-10.50, -65.40), (-11.00, -68.70), (-9.90, -70.60), (-7.50, -73.90),
    (-4.20, -70.00), (-1.20, -69.50), (1.20, -67.00), (2.00, -63.50), (5.20, -60.50),
    (3.20, -59.80), (1.50, -58.50), (2.30, -55.00), (2.20, -52.50),
]
BR_COL = {
    "PSOL": "#F2C200", "PT": "#CC0000", "PDT": "#E57373", "PSB": "#F57C00",
    "PSDB": "#4FC3F7", "MDB": "#2E7D32", "PSD": "#9CCC65", "AVANTE": "#F48FB1",
    "PODE": "#26A69A", "União": "#1565C0", "União–PP": "#1565C0", "PP": "#37474F",
    "PRD": "#8D6E63", "REP": "#00695C", "MISSÃO": "#7B1FA2", "NOVO": "#FF5722",
    "PL": "#0D2C6B", "PCdoB": "#AA00FF", "REDE": "#B39DDB", "PV": "#76FF03",
    "PROS": "#6A1B9A", "PPS": "#18FFFF", "SD": "#880E4F", "PR": "#8D6E63",
    "PHS": "#3E2723", "DEM": "#1565C0", "PTB": "#6200EA", "PRB": "#00695C",
    "PSC": "#EA80FC", "PATRI": "#E6EE9C", "PSL": "#0D2C6B",
}


def brazil():
    m = load("巴西/一院議會制", "生態模型.py", "br_model")
    for year in (2026, 2022, 2018):
        m.use_year(year)
        coord = {}
        with open(os.path.join(D, "巴西/一院議會制/資料", f"camara-{year}.csv"), encoding="utf-8") as f:
            for r in list(csv.reader(f))[1:]:
                coord[(r[0], int(r[2]), r[3])] = (float(r[5]), float(r[4]))
        units = m.load(year)
        smd, _, detail = m.single_seats(units)
        parts = []
        for uf, n in m.SMD_N.items():
            for part in m.cut(m.order([u for u in units if u[0] == uf]), n):
                parts.append(part)
        assert len(parts) == len(detail)
        pts = []
        for part, det in zip(parts, detail):
            la = lo = w = 0.0
            for u in part:
                c = coord[(u[0], u[2], u[3])]
                wt = u[4] or 1
                la += c[0] * wt
                lo += c[1] * wt
                w += wt
            pts.append((la / w, lo / w, det[3]))
        xscale = math.cos(math.radians(-14.0))
        ixscale = math.cos(math.radians(-23.2))
        cnt = figure(
            f"巴西 {year} 得票套本制度：單一 300 席的勝者（示意）",
            pts, (BR,), (-74.5, -33.5), (-34.5, 6.2), xscale, BR_COL,
            ((-47.5, -42.5), (-24.2, -22.0), 0.12, "聖保羅—里約", [0.06, 0.12, 0.34, 0.21], ixscale),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含選舉區座標依有效票加權；國界手描。",
            os.path.join(OUT, "巴西/一院議會制", "單一席次地圖", f"br-smd-{year}-塊.png"),
            step=0.35, legend_loc="upper right", figsize=(9.6, 9.6),
        )
        want = {k: v for k, v in smd.items() if v}
        assert cnt == want, (year, cnt, want)
        print("巴西", year, cnt)


# ---------------- 以色列（ITM 公里座標） ----------------
IL = [
    (798, 255), (795, 279), (740, 276), (710, 258), (665, 250), (615, 244),
    (520, 230), (440, 212), (382, 194), (386, 187), (455, 165), (540, 140),
    (582, 130), (622, 152), (668, 174), (715, 192), (748, 196), (778, 210), (795, 240),
]
IL_COL = {
    "巴拉德": "#6A1B9A", "聯合名單": "#2E7D32", "哈達什–塔阿勒": "#D81B60",
    "拉姆–巴拉德": "#7CB342", "拉姆": "#9CCC65", "梅雷茲": "#43A047", "民主聯盟": "#43A047",
    "民主黨": "#C62828", "工黨–梅雷茲": "#C62828", "工黨": "#E53935", "格謝爾": "#F06292",
    "未來黨": "#00B2E3", "Yashar": "#1A237E", "Together": "#00838F", "藍白": "#4A90D9",
    "國家團結": "#7E57C2", "我們的家": "#00695C", "庫拉努": "#4DD0E1", "新希望": "#5E35B1",
    "利庫德": "#1F4E9A", "沙斯": "#111111", "聖經猶太": "#6D6D6D", "澤胡特": "#FDD835",
    "亞哈德": "#C0CA33", "猶太之家": "#8D6E63", "新右翼": "#FB8C00", "亞米納": "#F57C00",
    "右翼聯盟": "#A1887F", "宗教錫安": "#B5651D", "猶太力量": "#FFB300",
}


def israel():
    m = load("以色列/一院議會制", "生態模型.py", "il_model")
    smd_n, _, _ = m.seats_layout(m.load("2022-11")[0])
    for label in ("2022-11", "2021-03", "2015-03"):
        coord = {}
        with open(os.path.join(D, "以色列/一院議會制/資料", f"knesset-{m.ELECTIONS[label]}.csv"), encoding="utf-8") as f:
            for r in list(csv.reader(f))[2:]:
                coord[(r[0], int(r[3]), int(r[4]))] = (float(r[7]), float(r[6]))   # (y, x)
        units, env, _ = m.load(label)
        smd, _, detail = m.single_seats(label, units, smd_n)
        # 重現 districts() 的逐塊分組以計算 ITM 加權中心
        parts = []
        for reg in m.REGIONS:
            rows = sorted((u for u in units if u[0] == reg), key=lambda u: u[1])
            n = smd_n[reg]
            target = sum(u[3] for u in rows) / n
            cur, made, acc = [], 0, 0
            for u in rows:
                cur.append(u)
                acc += u[3]
                if acc >= target * (made + 1) - u[3] / 2 and made < n - 1:
                    parts.append(cur)
                    cur, made = [], made + 1
            parts.append(cur)
        assert len(parts) == len(detail)
        pts = []
        for part, det in zip(parts, detail):
            sy = sx = sw = 0.0
            for u in part:
                # u[1] = (hilbert, 城鎮碼, 塊)
                cy, cx = coord[(u[0], u[1][1], u[1][2])]
                wt = u[3] or 1
                sy += cy * wt
                sx += cx * wt
                sw += wt
            pts.append((sy / sw, sx / sw, det[3]))
        cnt = figure(
            f"以色列 {label} 得票套本制度：單一 70 席的勝者（示意）",
            pts, (IL,), (105, 290), (375, 810), 1.0, IL_COL,
            ((172, 200), (652, 682), 1.5, "特拉維夫—中部", [0.06, 0.56, 0.34, 0.27], 1.0),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含票匭 ITM 座標依選舉人加權；輪廓手描。",
            os.path.join(OUT, "以色列/一院議會制", "單一席次地圖", f"il-smd-{label}-塊.png"),
            step=3.0, legend_loc="lower right", figsize=(8.2, 10.5),
        )
        want = {k: v for k, v in smd.items() if v}
        assert cnt == want, (label, cnt, want)
        print("以色列", label, cnt)


brazil()
israel()
