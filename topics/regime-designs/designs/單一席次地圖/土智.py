# -*- coding: utf-8 -*-
"""土耳其、智利：本制度單一選區勝者的色塊示意地圖（不精確）。

    python 土智.py .. ..

直接呼叫兩國正式 生態模型.py 的切區與 top-3 孔多賽結果，並斷言各黨單一席次總數與模型完全一致。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import figure, load_model, part_centroid, MAP_K  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load(folder, name, modname):
    return load_model(D, folder, name, modname)


# ---------------- 土耳其 ----------------
TR_EU = [(41.98, 28.00), (41.22, 29.05), (40.98, 28.98), (40.55, 26.85), (40.62, 26.05), (41.68, 26.55), (41.98, 27.20)]
TR_AS = [
    (41.22, 29.15), (41.15, 30.80), (42.02, 35.15), (41.05, 37.80), (41.55, 41.55),
    (41.15, 43.55), (39.70, 44.80), (37.15, 44.75), (37.20, 42.35), (36.85, 38.00),
    (35.85, 36.15), (36.80, 35.95), (36.15, 33.40), (36.90, 30.70), (36.25, 29.35),
    (37.05, 27.30), (38.45, 26.35), (39.55, 26.15), (40.40, 27.15), (40.40, 29.20),
    (40.98, 29.05),
]
TR_COL = {
    "TİP": "#C2185B", "DEM": "#7B3F98", "CHP": "#E30A17", "Yeni": "#E53935",
    "İYİ": "#2DB9E6", "IYI": "#2DB9E6", "Zafer": "#1F3A93", "Memleket": "#8E8E8E",
    "Anahtar": "#546E7A", "SP": "#5D9732", "YRP": "#1B5E20", "BBP": "#8D6E63",
    "MHP": "#7A1F2B", "AKP": "#F5A31A",
}


def turkey():
    m = load("土耳其/一院議會制", "生態模型.py", "tr_m")
    for tag, name in (("2023-05", "mv2023"), ("2018-06", "mv2018"),
                      ("2015-11", "mv2015k"), ("2015-06", "mv2015h")):
        m.CURRENT[0] = name
        units = m.load(name)
        smd, _, detail = m.single_seats(units)
        units2 = m.split_big(units, m.QUOTA)
        parts = []
        for reg, n in m.SMD_N.items():
            for part in m.cut(m.order([u for u in units2 if m.region(u) == reg]), n):
                parts.append(part)
        assert len(parts) == len(detail)
        pts = []
        for part, det in zip(parts, detail):
            la, lo = part_centroid(part)
            pts.append((la, lo, det[3]))
        cnt = figure(
            f"土耳其 {tag} 得票套本制度：單一 270 席的勝者（示意）",
            pts, (TR_EU, TR_AS), (25.2, 47.6), (34.4, 42.6), 39.0, TR_COL,
            ((28.60, 29.45), (40.82, 41.25), 0.025, "伊斯坦堡", [0.03, 0.08, 0.23, 0.23]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含縣市座標依選舉人加權；海岸線手描。",
            os.path.join(OUT, "土耳其/一院議會制", "單一席次地圖", f"tr-smd-{tag}-塊.png"),
            step=0.14, legend_loc="lower right", figsize=(12.2, 6.8),
        )
        assert cnt == {k: v for k, v in smd.items() if v}, (tag, cnt, smd)
        print("土耳其", tag, cnt)


# ---------------- 智利 ----------------
CL = [
    (-17.50, -69.50), (-18.45, -69.05), (-21.00, -68.40), (-23.00, -67.00), (-26.50, -68.40),
    (-29.50, -69.85), (-32.80, -70.00), (-35.50, -70.40), (-38.50, -71.00), (-41.50, -71.85),
    (-45.50, -71.65), (-49.00, -73.00), (-52.30, -68.50), (-55.00, -67.00), (-55.50, -69.50),
    (-52.50, -74.50), (-46.50, -75.20), (-42.00, -74.20), (-39.00, -73.40), (-36.50, -73.15),
    (-33.50, -71.75), (-30.00, -71.50), (-26.00, -70.75), (-22.00, -70.30), (-18.45, -70.40),
]
CL_COL = {
    "IZQ": "#8B0000", "PC": "#D32F2F", "FA": "#7B1FA2", "HUM": "#FF8F00", "PEV": "#2E7D32",
    "PRO": "#E64A19", "PS": "#EF5350", "FRVS": "#8BC34A", "PPD": "#FDD835", "PL": "#FFB300",
    "PR": "#6D4C41", "PDC": "#29B6F6", "DEM": "#5C6BC0", "AMA": "#FFEB3B", "PDG": "#9E9D24",
    "EVO": "#00ACC1", "RN": "#1565C0", "UDI": "#283593", "REP": "#0B3C5D", "PSC": "#4E342E", "PNL": "#212121",
}


def chile():
    m = load("智利/共用", "生態模型.py", "cl_m")
    for year in (2025, 2017):
        m.YEAR[0] = year
        us = m.units(year)
        want, _, _ = m.single_seats(us)
        pts = []
        for reg in m.REGIONS:
            for part in m.cut([u for u in us if u[0] == reg], m.SMD_N[reg]):
                d = {}
                for u in part:
                    for p, v in u[5].items():
                        d[p] = d.get(p, 0) + v
                cands = [p for p in d if p in m.POS and d[p] > 0]
                _g = m.voter_groups(cands)
                _w = lambda s, d=d: d.get(s, 0)
                finals = m._finals_for({p: d[p] for p in cands}, MAP_K,
                                       lambda f, _g=_g, _w=_w: f[0] if len(f) == 1 else m.pairwise_winner(f, _g, _w)[0],
                                       m.POS)
                w, _, _ = m.pairwise_winner(finals, _g, _w)
                la, lo = part_centroid(part)
                pts.append((la, lo, w))
        cnt = figure(
            f"智利 {year} 得票套本制度：單一 108 席的勝者（示意）",
            pts, (CL,), (-83.0, -65.5), (-55.8, -17.0), -35.0, CL_COL,
            ((-71.00, -70.40), (-33.75, -33.25), 0.025, "聖地牙哥", [0.04, 0.50, 0.37, 0.24]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票所座標依有效票加權；國界手描。",
            os.path.join(OUT, "智利/一院議會制", "單一席次地圖", f"cl-smd-{year}-塊.png"),
            step=0.18, legend_loc="lower left", figsize=(8.2, 12.2),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("智利", year, cnt)


turkey()
chile()
