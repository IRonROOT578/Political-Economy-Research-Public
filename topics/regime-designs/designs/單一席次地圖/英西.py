# -*- coding: utf-8 -*-
"""英國、西班牙：本制度單一選區勝者的色塊示意地圖（不精確）。

    python 英西.py .. ..

直接呼叫兩國正式 生態模型.py 的切區與 top-3 孔多賽結果，並斷言各黨單一席次總數與模型完全一致。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import figure, load_model  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load(folder, name, modname):
    return load_model(D, folder, name, modname)


# ---------------- 英國 ----------------
GB = [
    (50.07, -5.70), (50.65, -4.65), (51.20, -4.10), (51.45, -3.10), (51.60, -5.25),
    (52.50, -4.10), (53.30, -4.65), (53.35, -3.10), (54.50, -3.55), (54.90, -4.90),
    (55.85, -5.60), (56.90, -5.85), (58.55, -5.05), (58.65, -3.05), (57.65, -4.05),
    (57.68, -1.80), (56.45, -2.85), (55.95, -2.05), (55.00, -1.40), (54.00, -0.10),
    (53.55, 0.15), (52.95, 0.35), (52.95, 1.35), (52.45, 1.75), (51.85, 1.30),
    (51.45, 0.70), (51.35, 1.45), (51.05, 1.35), (50.75, 0.25), (50.80, -1.10),
    (50.60, -2.45), (50.35, -4.15),
]
NI = [
    (55.20, -6.10), (55.20, -7.00), (54.95, -7.40), (54.55, -8.15),
    (54.15, -7.75), (54.25, -6.95), (54.05, -6.15), (54.45, -5.45), (54.85, -5.75),
]
UK_COL = {
    "SF": "#326760", "SDLP": "#2AA82C", "Green": "#02A95B", "SNP": "#E6D02E",
    "PC": "#005B54", "Lab": "#E4003B", "Alliance": "#F6CB2F", "LD": "#FAA61A",
    "Con": "#0087DC", "Reform": "#12B6CF", "UUP": "#48A5EE", "DUP": "#D46A4C", "TUV": "#0C3A6A",
}


def uk():
    m = load("英國/一院議會制", "生態模型.py", "uk_model")
    for year, file_y in ((2024, 2024), (2019, 2019), (2017, 2017), (1997, 1997), (1983, 1983)):
        m.CURRENT[0] = year
        coord = {}
        with open(os.path.join(D, "英國/一院議會制/資料", f"ge-{file_y}.csv"), encoding="utf-8") as f:
            for r in list(csv.reader(f))[1:]:
                coord[(r[0], r[1])] = (float(r[3]), float(r[2]))
        units = m.sincere_bloc(m.load(file_y))
        smd, _, detail = m.single_seats(units)
        parts = []
        for reg, n in sorted(m.SMD_N.items()):
            for part in m.cut(m.order([u for u in units if u[0] == reg]), n):
                parts.append(part)
        assert len(parts) == len(detail)
        pts = []
        for part, det in zip(parts, detail):
            la = lo = w = 0.0
            for u in part:
                c = coord[(u[0], u[3])]
                wt = u[4] or 1
                la += c[0] * wt
                lo += c[1] * wt
                w += wt
            pts.append((la / w, lo / w, det[3]))
        cnt = figure(
            f"英國 {year} 得票套本制度：單一 240 席的勝者（示意）",
            pts, (GB, NI), (-8.5, 2.3), (49.8, 59.0), 54.5, UK_COL,
            ((-0.55, 0.35), (51.25, 51.72), 0.025, "大倫敦", [0.60, 0.62, 0.31, 0.22]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含國會選區座標依有效票加權；海岸線手描。含北愛爾蘭。",
            os.path.join(OUT, "英國/一院議會制", "單一席次地圖", f"uk-smd-{year}-塊.png"),
            step=0.10, legend_loc="lower left",
        )
        want = {k: v for k, v in smd.items() if v}
        assert cnt == want, (year, cnt, want)
        print("英國", year, cnt)


# ---------------- 西班牙 ----------------
ES = [
    (43.40, -9.25), (43.75, -7.90), (43.55, -5.65), (43.45, -3.80), (43.35, -1.80),
    (42.75, 0.00), (42.45, 3.20), (41.80, 3.05), (41.35, 2.15), (40.70, 0.85),
    (39.50, -0.30), (38.75, 0.20), (37.60, -0.70), (36.75, -2.15), (36.70, -4.40),
    (36.02, -5.60), (36.55, -6.30), (37.20, -7.40), (38.05, -7.00), (39.00, -7.05),
    (39.65, -7.50), (40.25, -6.85), (41.05, -6.90), (41.95, -6.60), (41.85, -8.85),
    (42.90, -9.25),
]
BAL = [(39.95, 3.15), (39.70, 3.45), (39.30, 3.05), (39.55, 2.35)]
CAN_W = [(28.55, -16.20), (28.00, -16.65), (28.35, -16.90)]
CAN_E = [(28.15, -15.40), (27.75, -15.60), (28.05, -15.80)]
CAN_F = [(29.15, -13.45), (28.05, -14.35), (28.55, -14.15)]
ES_COL = {
    "CUP": "#8B0000", "PODE": "#6B2E68", "BILDU": "#B5CF18", "SUMAR": "#E51C55",
    "BNG": "#76B3DD", "ERC": "#FFB232", "PSOE": "#E30613", "CC": "#FFD700",
    "PNV": "#008000", "JUNTS": "#00C3B2", "Cs": "#EB6109", "PP": "#1D84CE",
    "UPN": "#2A52BE", "VOX": "#63BE21", "PCE": "#9B1B30", "IU": "#9B1B30",
    "EE": "#7A1F5C", "COMPROMIS": "#E87722", "UPyD": "#E5007D", "CDS": "#00A19A",
    "UCD": "#F07D00", "CiU": "#22409A", "FAC": "#4FA3A5", "AP": "#5DA9E9",
    "EA": "#5C8A3A", "NaBai": "#D7262D", "FV": "#F28C28", "ADEL": "#2E8B57", "SALF": "#5B3A1A",
}


def spain():
    m = load("西班牙/一院議會制", "生態模型.py", "es_model")
    for tag, name in (("2026-11", "congreso-2026"), ("2023-07", "congreso-2023"), ("2019-11", "congreso-2019"),
                      ("2011-11", "congreso-201111"), ("2004-03", "congreso-200403"),
                      ("1996-03", "congreso-199603"), ("1982-10", "congreso-198210")):
        m.CURRENT[0] = name
        m.use_name(name)
        units = m.load(name)
        smd, _, detail = m.single_seats(units)
        units2 = m.split_big(units, m.QUOTA, m.SPLIT_K)
        parts = []
        for reg, n in m.SMD_N.items():
            for part in m.cut(m.order([u for u in units2 if m.region(u) == reg]), n):
                parts.append(part)
        assert len(parts) == len(detail)
        pts = []
        for part, det in zip(parts, detail):
            la = lo = w = 0.0
            for u in part:
                wt = u[4] or 1
                lo += u[2] * wt
                la += u[3] * wt
                w += wt
            pts.append((la / w, lo / w, det[3]))
        can = [p for p in pts if p[0] < 35]
        cnt = figure(
            f"西班牙 {tag} 得票套本制度：單一 210 席的勝者（示意）",
            pts, (ES, BAL), (-9.6, 4.4), (35.4, 44.1), 40.0, ES_COL,
            ((-4.15, -3.25), (40.15, 40.75), 0.025, "馬德里", [0.65, 0.13, 0.27, 0.22]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含市鎮座標依選舉人加權；海岸線手描。左下小框為加那利群島。",
            os.path.join(OUT, "西班牙/一院議會制", "單一席次地圖", f"es-smd-{tag}-塊.png"),
            step=0.14, legend_loc="upper right",
            extra_insets=[(can, (CAN_W, CAN_E, CAN_F), (-18.2, -13.2), (27.5, 29.4), 28.5, 0.15, "加那利群島", [0.05, 0.13, 0.27, 0.14])],
            count_pts=pts, figsize=(10, 8.8),
        )
        want = {k: v for k, v in smd.items() if v}
        assert cnt == want, (tag, cnt, want)
        print("西班牙", tag, cnt)


uk()
spain()
