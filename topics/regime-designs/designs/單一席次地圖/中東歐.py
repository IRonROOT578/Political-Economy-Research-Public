# -*- coding: utf-8 -*-
"""波蘭、捷克、斯洛伐克、匈牙利：本制度單一選區勝者的色塊示意地圖（不精確）。

    python 中東歐.py .. ..

直接呼叫四國正式 生態模型.py 的切區與 top-3 孔多賽結果，並斷言各黨單一席次總數與模型完全一致。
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


# ---------------- 波蘭 ----------------
PL = [
    (53.92, 14.22), (54.45, 16.30), (54.83, 18.30), (54.35, 19.65), (54.37, 22.79),
    (53.95, 23.52), (52.70, 23.95), (52.10, 23.60), (51.50, 23.65), (50.85, 24.15),
    (50.10, 23.40), (49.00, 22.85), (49.35, 21.10), (49.18, 20.00), (49.50, 18.85),
    (50.00, 18.00), (50.25, 16.90), (50.78, 15.50), (50.87, 14.82), (51.80, 14.65),
    (52.60, 14.55), (53.25, 14.12),
]
PL_COL = {
    "Razem": "#870F57", "Lewica": "#AC145A", "ZL": "#D81B60", "SLD": "#D81B60", "LiD": "#D81B60",
    "RP": "#7B1FA2", "KO": "#F68F2D", "PO": "#F68F2D", "N": "#0088CC", "PL2050": "#F9C013",
    "TD": "#E5B800", "MN": "#5B8C5A", "PSL": "#1BB100", "BS": "#777777", "Kukiz15": "#4E342E",
    "R+": "#4E7DC1", "PiS": "#263778", "Konf": "#122746", "KORWiN": "#122746", "KKP": "#6B3A1E",
}


def poland():
    m = load("波蘭/一院議會制", "生態模型.py", "pl_m")
    for year in (2023, 2019, 2015, 2011, 2007):
        m.CUR_YEAR[0] = year
        us = m.units(year)
        want, _, _ = m.single_seats(us)
        pts = []
        pos_map = m.cur_pos()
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
            f"波蘭 {year}-10 得票套本制度：單一 204 席的勝者（示意）",
            pts, (PL,), (13.8, 24.5), (48.7, 55.1), 52.0, PL_COL,
            ((20.75, 21.30), (52.08, 52.38), 0.02, "華沙", [0.04, 0.11, 0.25, 0.21]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票所座標依有效票加權；國界手描。",
            os.path.join(OUT, "波蘭/一院議會制", "單一席次地圖", f"pl-smd-{year}-塊.png"),
            step=0.11, legend_loc="upper left", figsize=(9.6, 8.8),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("波蘭", year, cnt)


# ---------------- 捷克 ----------------
CZ = [
    (50.32, 12.10), (50.85, 14.15), (51.05, 14.35), (50.85, 15.10), (50.65, 16.05),
    (50.25, 17.50), (49.95, 18.30), (49.55, 18.85), (49.00, 17.95), (48.62, 16.95),
    (48.85, 15.90), (48.55, 14.30), (48.80, 13.80), (49.30, 13.05), (49.85, 12.40),
]
CZ_COL = {
    "Piráti": "#000000", "Zelení": "#60B44C", "SZ": "#60B44C", "SPOLU": "#23238E",
    "PirSTAN": "#808080", "STAN": "#2DB3A8", "TOP09": "#7C0F7C", "KDU": "#F2C200",
    "ODS": "#1E64C8", "ČSSD": "#F07D00", "SOCDEM": "#EC5800", "ANO": "#4FC3F7",
    "Přísaha": "#8B5A2B", "AUTO": "#C2185B", "Svobodní": "#009A6E", "KSČM": "#CC0000",
    "Stačilo!": "#E53935", "Stačilo": "#E53935", "Úsvit": "#8D6E63", "SPD": "#6D1B1B",
}


def czechia():
    m = load("捷克/兩院議會制", "生態模型.py", "cz_m")
    for year in (2025, 2021, 2017, 2013):
        m.use_year(year)
        want, _, by = m.smd_seats(year, m.SMD_N)
        us = m.units(year)
        pts = []
        for r, n in m.SMD_N.items():
            parts = m.cut([u for u in us if u[0] == r], n)
            wins = by[r]
            assert len(parts) == len(wins)
            for part, w in zip(parts, wins):
                la, lo = part_centroid(part)
                pts.append((la, lo, w))
        cnt = figure(
            f"捷克 {year}-10 得票套本制度：眾議院單一 110 席的勝者（示意）",
            pts, (CZ,), (11.9, 19.2), (48.3, 51.3), 49.8, CZ_COL,
            ((14.20, 14.70), (49.94, 50.18), 0.018, "布拉格", [0.04, 0.10, 0.27, 0.22]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票區座標依有效票加權；國界手描。",
            os.path.join(OUT, "捷克/兩院議會制", "單一席次地圖", f"cz-smd-{year}-塊.png"),
            step=0.07, legend_loc="upper right", figsize=(10.5, 6.8),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("捷克", year, cnt)


# ---------------- 斯洛伐克 ----------------
SK = [
    (48.14, 16.95), (48.62, 17.00), (48.95, 17.85), (49.52, 18.85), (49.40, 19.60),
    (49.18, 20.15), (49.40, 21.25), (49.08, 22.56), (48.38, 22.15), (48.55, 20.50),
    (48.10, 19.80), (47.82, 18.75), (47.76, 17.85),
]
SK_COL = {
    "PS": "#00BDFF", "SaS": "#A6CE39", "Demokrati": "#2B4C9A", "ZaĽudí": "#F5A623",
    "Sieť": "#00897B", "MostHid": "#F28C28", "OĽaNO": "#BED62F", "Slovensko": "#C2D52E",
    "KDH": "#FFD100", "Aliancia": "#2E8B57", "DobráVoľba": "#7FB3D5", "Hlas": "#8A1538",
    "SmeRodina": "#E30613", "Smer": "#D82222", "SNS": "#1E3A8A", "Republika": "#004B87",
    "Vlasť": "#5D4037", "ĽSNS": "#1B5E20",
}


def slovakia():
    m = load("斯洛伐克/一院議會制", "生態模型.py", "sk_m")
    base_pos = dict(m.POS)
    for year in (2023, 2020, 2016):
        m.POS.clear()
        m.POS.update(base_pos)
        m.POS.update(m.POS_BY_YEAR.get(year, {}))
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
            f"斯洛伐克 {year} 得票套本制度：單一 90 席的勝者（示意）",
            pts, (SK,), (16.7, 22.8), (47.6, 49.8), 48.7, SK_COL,
            ((16.95, 17.30), (48.05, 48.25), 0.015, "布拉提斯拉瓦", [0.68, 0.11, 0.25, 0.23]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票區座標依有效票加權；國界手描。",
            os.path.join(OUT, "斯洛伐克/一院議會制", "單一席次地圖", f"sk-smd-{year}-塊.png"),
            step=0.06, legend_loc="upper left", figsize=(10.8, 6.2),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("斯洛伐克", year, cnt)


# ---------------- 匈牙利 ----------------
HU = [
    (47.00, 16.12), (47.72, 16.65), (47.95, 17.25), (47.75, 18.75), (48.10, 19.65),
    (48.55, 20.70), (48.40, 22.15), (47.95, 22.88), (47.20, 21.85), (46.25, 21.10),
    (46.15, 20.10), (45.75, 18.45), (46.30, 17.00), (46.50, 16.40),
]
HU_COL = {
    "DK": "#0067AA", "EGYSÉG": "#7B68EE", "MKKP": "#E2007A", "TISZA": "#ED1C24",
    "德意志族": "#5B8C5A", "FIDESZ": "#FD8100", "MI": "#698C0C",
}


def hungary():
    m = load("匈牙利/一院議會制", "生態模型.py", "hu_m")
    for year in (2026, 2022):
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
            f"匈牙利 {year}-04 得票套本制度：單一 120 席的勝者（示意）",
            pts, (HU,), (16.0, 23.1), (45.6, 48.7), 47.2, HU_COL,
            ((18.88, 19.35), (47.35, 47.62), 0.018, "布達佩斯", [0.02, 0.65, 0.21, 0.17]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝所含投票所座標依有效票加權；國界手描。",
            os.path.join(OUT, "匈牙利/一院議會制", "單一席次地圖", f"hu-smd-{year}-塊.png"),
            step=0.07, legend_loc="lower right", figsize=(10.5, 7.0),
        )
        assert cnt == {k: v for k, v in want.items() if v}, (year, cnt, want)
        print("匈牙利", year, cnt)


poland()
czechia()
slovakia()
hungary()
