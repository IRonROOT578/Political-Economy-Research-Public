"""南非：本制度單一 240 席的勝者，色塊示意地圖（不精確）。

    python 南非.py .. ..

資料只有「省、市碼、投票區」，沒有座標。各投票區的位置：八個大都會（約翰尼斯堡、茨瓦內、埃庫爾胡萊尼、開普敦、
德班、曼德拉灣、水牛城、曼高翁）用都會近似中心，其餘用所屬省的近似中心；選區中心依有效票加權，同點以螺旋小位移錯開。
國界手描，未挖出賴索托與史瓦帝尼。附豪登放大圖。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import MAP_K, figure, load_model  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]

ZA = [(-28.63, 16.45), (-28.45, 19.0), (-28.40, 20.0), (-24.75, 20.0), (-25.40, 23.0), (-25.60, 25.5), (-24.70, 26.5),
      (-23.50, 27.5), (-22.40, 29.0), (-22.30, 31.3), (-25.40, 31.95), (-26.00, 32.0), (-26.85, 32.89), (-28.80, 32.1),
      (-29.90, 31.05), (-31.60, 29.5), (-33.00, 27.9), (-33.95, 25.6), (-34.00, 23.4), (-34.40, 21.4), (-34.83, 20.0),
      (-34.36, 18.5), (-33.90, 18.4), (-32.80, 17.9), (-31.00, 17.4), (-29.60, 16.95)]
METRO = {"JHB": (-26.20, 28.04), "TSH": (-25.75, 28.19), "EKU": (-26.15, 28.35), "CPT": (-33.93, 18.60),
         "ETH": (-29.86, 30.98), "NMA": (-33.90, 25.50), "BUF": (-32.95, 27.60), "MAN": (-29.12, 26.21)}
PROV = {"Gauteng": (-26.30, 28.00), "Western Cape": (-33.40, 20.90), "KwaZulu-Natal": (-28.70, 30.80),
        "Eastern Cape": (-32.30, 26.40), "Free State": (-28.80, 26.50), "Northern Cape": (-29.50, 21.90),
        "North West": (-26.20, 25.60), "Mpumalanga": (-25.60, 30.00), "Limpopo": (-23.80, 29.40)}
COL = {"非國大": "#00843D", "民主聯盟": "#005BA6", "民族之矛": "#6B3E26", "經濟自由鬥士": "#C8102E", "因卡塔": "#FF8C00",
       "愛國聯盟": "#7FBF3F", "自由陣線": "#F2A900", "人民大會黨": "#F5D000", "國家自由黨": "#8E44AD", "少數陣線": "#4B0082", "獨立民主黨": "#FF69B4"}


def where(u):
    prov, muni, _ = u[1]
    return METRO.get(muni.split(" ")[0], PROV[prov])


def main():
    m = load_model(D, "南非/一院議會制", "生態模型.py", "za_m")
    for y in (2024, 2019, 2014, 2009):
        m.YEAR[0] = y
        us = m.units(y)
        want, _, _ = m.single_seats(us)
        pts = []
        for prov in m.PROV_ORDER:
            for part in m.cut([u for u in us if u[1][0] == prov], m.SMD_N[prov]):
                d = {}
                for u in part:
                    for p, v in u[5].items():
                        d[p] = d.get(p, 0) + v
                cands = [p for p in d if p in m.POS and d[p] > 0]
                g = m.voter_groups(cands, m.TYPES)
                w8 = lambda s, d=d: d.get(s, 0)
                finals = m._finals_for({p: d[p] for p in cands}, MAP_K,
                                       lambda f, g=g, w8=w8: f[0] if len(f) == 1 else m.pairwise_winner(f, g, w8)[0],
                                       {p: m.P(p) for p in m.POS}, withdraw=True)
                w = m.pairwise_winner(finals, g, w8)[0]
                la = lo = tw = 0.0
                for u in part:
                    c, wt = where(u), u[4] or 1
                    la += c[0] * wt
                    lo += c[1] * wt
                    tw += wt
                pts.append((la / tw, lo / tw, w))
        cnt = figure(
            f"南非 {y} 得票套本制度：單一 240 席的勝者（示意）",
            pts, (ZA,), (16.0, 33.3), (-35.2, -21.8), -29.0, COL,
            ((27.55, 28.75), (-26.75, -25.45), 0.03, "豪登", [0.02, 0.62, 0.30, 0.28]),
            "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝都會或省的近似中心依有效票加權並以螺旋位移錯開；國界手描，未挖出賴索托、史瓦帝尼。",
            os.path.join(OUT, "南非/一院議會制", "單一席次地圖", f"za-smd-{y}-塊.png"),
            step=0.18, legend_loc="lower right", figsize=(10.4, 8.4), count_pts=pts,
        )
        assert cnt == {k: v for k, v in want.items() if v}, (y, cnt, want)
        print("南非", y, cnt)


main()
sys.stdout.flush()
os._exit(0)
