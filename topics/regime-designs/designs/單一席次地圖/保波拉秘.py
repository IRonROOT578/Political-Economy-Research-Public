# -*- coding: utf-8 -*-
"""保加利亞、愛沙尼亞、拉脫維亞、秘魯：本制度單一選區勝者的色塊示意地圖（不精確）。

    python 保波拉秘.py .. ..

直接呼叫四國正式 生態模型.py 的切區與 top-3 孔多賽結果，並斷言各黨單一席次總數與模型完全一致。
輸出至 <OUT>/<國家>/。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import figure, load_model, part_centroid, MAP_K  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]


# ---------------- 保加利亞 ----------------
BG = [
    (44.21, 22.67), (43.82, 23.00), (43.75, 24.85), (44.00, 26.00), (44.12, 27.25),
    (43.73, 28.58), (43.20, 27.95), (42.50, 27.55), (41.98, 28.02), (41.92, 26.55),
    (41.40, 26.15), (41.25, 25.25), (41.35, 23.35), (42.15, 22.36), (43.15, 22.65),
    (43.85, 22.36),
]
BG_COL = {
    "PP–DB": "#F2C200", "PP": "#F2C200", "DB": "#1B5E20", "GERB": "#0054A6",
    "DPS": "#00A3E0", "ITN": "#5B9BD5", "APS": "#2E8B57", "進步保加利亞": "#7B1FA2",
    "MECh": "#FF7F00", "社會黨": "#DB0F28", "Velichie": "#8B5A2B", "復興": "#556B2F",
}


def bulgaria():
    m = load_model(D, "保加利亞/一院議會制", "生態模型.py", "bg_m")
    coords = []
    with open(os.path.join(D, "保加利亞/一院議會制/資料/bg-2024.csv"), encoding="utf-8") as f:
        for r in list(csv.reader(f))[1:]:
            coords.append((r[0], float(r[4]) if r[4] else None, float(r[5]) if r[5] else None))   # (區, lon, lat)
    for tag, key in (("2026-04", "2026-04 大選"), ("2024-10", "2024-10 大選")):
        fp = m.SCENARIOS[key]
        want, _, _ = m.single_seats(fp)
        us = m.scaled_units(fp)
        assert len(us) == len(coords)
        paired = [(u[0], u[1], c[1], c[2]) for u, c in zip(us, coords)]
        parties = [p for p in fp if p != "其他"]
        groups = m.voter_groups(parties)
        pts = []
        for reg in m.REGIONS:
            reg_pairs = [x for x in paired if x[0] == reg]
            parts = m.cut([(x[0], x[1]) for x in reg_pairs], m.SMD_N[reg])
            idx = 0
            for part in parts:
                chunk = reg_pairs[idx:idx + len(part)]
                idx += len(part)
                d = {}
                la = lo = wt = 0.0
                for _, xv, lon, lat in chunk:
                    s = sum(xv.values()) or 1.0
                    if lon is not None and lat is not None:
                        lo += lon * s
                        la += lat * s
                        wt += s
                    for k, v in xv.items():
                        d[k] = d.get(k, 0) + v
                t = sum(d.values())
                d = {k: 100 * v / t for k, v in d.items()}
                _w = lambda s, d=d: d.get(s, 0)
                finals = m._finals_for({p: d.get(p, 0) for p in parties}, MAP_K,
                                       lambda f, groups=groups, _w=_w: f[0] if len(f) == 1 else m.pairwise_winner(f, groups, _w)[0],
                                       m.POS)
                w, _, _ = m.pairwise_winner(finals, groups, _w)
                pts.append((la / wt, lo / wt, w))
        cnt = figure(
            f"保加利亞 {tag} 得票套本制度：單一 100 席的勝者（示意）",
            pts, (BG,), (22.1, 29.0), (41.0, 44.5), 42.7, BG_COL,
            ((23.15, 23.52), (42.58, 42.80), 0.015, "索非亞", [0.02, 0.06, 0.21, 0.17]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝2024-10 逐投票所座標依票數加權；國界手描。",
            os.path.join(OUT, "保加利亞/一院議會制", "單一席次地圖", f"bg-smd-{tag}-塊.png"),
            step=0.07, legend_loc="upper right", figsize=(10.4, 7.2),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (tag, cnt, want)
        print("保加利亞", tag, cnt)


# ---------------- 愛沙尼亞 ----------------
EE = [
    (59.45, 24.75), (59.58, 25.80), (59.45, 27.95), (59.00, 27.75), (58.35, 27.55),
    (57.52, 27.35), (57.62, 26.45), (57.88, 24.40), (58.35, 24.50), (58.55, 23.60),
    (59.00, 23.45), (59.35, 24.05),
]
EE_SA = [(58.60, 22.70), (58.35, 23.10), (58.00, 22.05), (58.45, 21.85)]
EE_HI = [(59.08, 22.75), (58.82, 23.05), (58.78, 22.35), (58.95, 22.10)]
EE_COL = {
    "SDE": "#E10600", "RE": "#FFE200", "E200": "#2E3A87", "EER": "#6AB023",
    "PP": "#F28C28", "IE": "#00AEEF", "KESK": "#007557", "EKRE": "#0072CE",
    "ERK": "#3B5998", "EÜVP": "#8B0000", "IRL": "#00AEEF", "EVA": "#8E24AA",
}


def estonia():
    m = load_model(D, "愛沙尼亞/一院議會制", "生態模型.py", "ee_m")
    for year in (2023, 2019, 2015):
        m.use_year(year)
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
            f"愛沙尼亞 {year}-03 得票套本制度：單一 61 席的勝者（示意）",
            pts, (EE, EE_SA, EE_HI), (21.5, 28.4), (57.3, 59.8), 58.6, EE_COL,
            ((24.55, 24.95), (59.35, 59.52), 0.015, "塔林", [0.04, 0.64, 0.23, 0.18]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票所座標依有效票加權；海岸線手描。",
            os.path.join(OUT, "愛沙尼亞/一院議會制", "單一席次地圖", f"ee-smd-{year}-塊.png"),
            step=0.06, legend_loc="lower left", figsize=(10.2, 7.2),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("愛沙尼亞", year, cnt)


# ---------------- 拉脫維亞 ----------------
LV = [
    (57.76, 22.60), (57.10, 23.15), (57.05, 24.10), (57.88, 24.35), (58.05, 25.35),
    (57.55, 27.35), (56.85, 27.95), (56.15, 28.20), (55.70, 26.60), (56.15, 25.00),
    (56.35, 23.45), (56.15, 21.10), (57.00, 21.05),
]
LV_COL = {
    "PRO": "#E4007C", "JV": "#9ACD32", "AP": "#F7A600", "NA": "#8B0000", "AS": "#FFD400",
    "K": "#1F3A93", "ZZS": "#2E8B57", "Rep": "#5B8DB8", "MMN": "#7FB3D5", "KuK": "#B07AA1",
    "LPV": "#B22222", "SDPS": "#E2372E", "SV": "#7B1FA2", "S!": "#4E342E", "LKS": "#2F4F4F",
    "KPV": "#00ACC1", "LRA": "#A1887F",
}


def latvia():
    m = load_model(D, "拉脫維亞/一院議會制", "生態模型.py", "lv_m")
    for year in (2026, 2022, 2018):
        m.use_year(year)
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
            f"拉脫維亞 {year}-10 得票套本制度：單一 60 席的勝者（示意）",
            pts, (LV,), (20.7, 28.5), (55.5, 58.3), 56.9, LV_COL,
            ((23.92, 24.32), (56.86, 57.05), 0.015, "里加", [0.04, 0.59, 0.25, 0.21]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票所座標依有效票加權；國界手描。",
            os.path.join(OUT, "拉脫維亞/一院議會制", "單一席次地圖", f"lv-smd-{year}-塊.png"),
            step=0.06, legend_loc="lower left", figsize=(10.4, 7.0),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("拉脫維亞", year, cnt)


# ---------------- 秘魯 ----------------
PE = [
    (-3.40, -80.30), (-4.70, -81.32), (-6.00, -81.10), (-8.10, -79.05), (-11.95, -77.15),
    (-14.05, -76.35), (-16.25, -73.65), (-18.35, -70.38), (-17.50, -69.50), (-15.00, -69.30),
    (-12.50, -68.65), (-10.00, -70.60), (-7.40, -73.95), (-4.20, -70.00), (-0.05, -75.20),
    (-3.00, -77.80), (-4.60, -79.00),
]
PE_COL = {
    "PL": "#C62828", "JP": "#43A047", "FA": "#66BB6A", "AN": "#AD1457", "PNP": "#B71C1C",
    "UPP": "#8D6E63", "PBG": "#00897B", "FREPAP": "#558B2F", "OBRAS": "#F9A825", "AP": "#D84315",
    "SP": "#1E88E5", "PLG": "#5E35B1", "PM": "#8E24AA", "Pod": "#3949AB", "APP": "#1565C0",
    "PPT": "#26A69A", "VN": "#90A4AE", "FP": "#FF6F00", "AvP": "#0D47A1", "RP": "#00B8D4",
}


def peru():
    m = load_model(D, "秘魯/共用", "生態模型.py", "pe_m")
    for year in (2026, 2021):
        m.YEAR[0] = year
        us = m.units(year)
        want, _, _ = m.single_seats(us)
        pos_map = m.cur_pos() if hasattr(m, "cur_pos") else m.POS
        pts = []
        for reg in m.REGIONS:
            for part in m.cut([u for u in us if u[0] == reg], m.SMD_N[reg]):
                d = {}
                for u in part:
                    for p, v in u[5].items():
                        d[p] = d.get(p, 0) + v
                cands = [p for p in d if p in pos_map and d[p] > 0]
                _g = m.voter_groups(cands)
                _w = lambda s, d=d: d.get(s, 0)
                finals = m._finals_for({p: d[p] for p in cands}, MAP_K,
                                       lambda f, _g=_g, _w=_w: f[0] if len(f) == 1 else m.pairwise_winner(f, _g, _w)[0],
                                       pos_map)
                w, _, _ = m.pairwise_winner(finals, _g, _w)
                la, lo = part_centroid(part)
                pts.append((la, lo, w))
        cnt = figure(
            f"秘魯 {year}-04 得票套本制度：單一 96 席的勝者（示意）",
            pts, (PE,), (-82.0, -68.0), (-18.8, 0.5), -10.0, PE_COL,
            ((-77.20, -76.80), (-12.28, -11.82), 0.015, "利馬", [0.05, 0.14, 0.28, 0.24]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票塊座標依有效票加權；國界手描。",
            os.path.join(OUT, "秘魯/一院議會制", "單一席次地圖", f"pe-smd-{year}-塊.png"),
            step=0.18, legend_loc="upper right", figsize=(8.8, 10.6),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("秘魯", year, cnt)


bulgaria()
estonia()
latvia()
peru()
