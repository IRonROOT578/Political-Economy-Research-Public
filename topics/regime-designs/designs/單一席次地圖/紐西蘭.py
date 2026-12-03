"""紐西蘭：本制度單一 72 席的勝者，色塊示意地圖（不精確）。

    python 紐西蘭.py ../紐西蘭/一院議會制 ..

每個新單一選區的位置＝其投票所所屬現行選區的近似中心座標，依有效票加權平均；
同一點的多個選區以螺旋小位移錯開。海岸線是手描的粗略多邊形。奧克蘭另放放大圖。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _繪圖 import figure, load_model, MAP_K  # noqa: E402

FOLDER, OUT = sys.argv[1], sys.argv[2]
m = load_model(FOLDER, "", "生態模型.py", "nzm")

# 現行選區近似中心（緯度、經度）
C = {
 "Auckland Central": (-36.85, 174.76), "Epsom": (-36.89, 174.77), "Mt Albert": (-36.88, 174.72), "Mt Roskill": (-36.91, 174.73),
 "Maungakiekie": (-36.91, 174.80), "Tāmaki": (-36.87, 174.85), "Kelston": (-36.90, 174.66), "New Lynn": (-36.92, 174.68),
 "Te Atatū": (-36.85, 174.64), "Northcote": (-36.80, 174.74), "North Shore": (-36.79, 174.77), "East Coast Bays": (-36.73, 174.73),
 "Upper Harbour": (-36.76, 174.68), "Whangaparāoa": (-36.62, 174.73), "Helensville": (-36.68, 174.45), "Kaipara ki Mahurangi": (-36.45, 174.55),
 "Rodney": (-36.45, 174.62), "Botany": (-36.93, 174.91), "Pakuranga": (-36.89, 174.89), "Panmure-Ōtāhuhu": (-36.93, 174.84),
 "Manukau East": (-36.96, 174.87), "Māngere": (-36.97, 174.79), "Manurewa": (-37.02, 174.89), "Takanini": (-37.04, 174.93),
 "Papakura": (-37.07, 174.95), "Hunua": (-37.15, 175.10), "Port Waikato": (-37.30, 174.90), "Tāmaki Makaurau": (-36.92, 174.80),
 "Northland": (-35.40, 173.90), "Whangarei": (-35.72, 174.32), "Whangārei": (-35.72, 174.32), "Te Tai Tokerau": (-35.30, 173.70),
 "Hamilton East": (-37.79, 175.31), "Hamilton West": (-37.78, 175.25), "Waikato": (-37.90, 175.55), "Coromandel": (-37.00, 175.70),
 "Taupō": (-38.70, 176.00), "Rotorua": (-38.14, 176.25), "Bay of Plenty": (-37.85, 176.50), "Tauranga": (-37.69, 176.17),
 "East Coast": (-38.30, 177.70), "Hauraki-Waikato": (-37.55, 175.20), "Waiariki": (-38.25, 176.70), "Taranaki-King Country": (-38.60, 175.00),
 "New Plymouth": (-39.06, 174.08), "Napier": (-39.49, 176.91), "Tukituki": (-39.65, 176.75), "Ikaroa-Rāwhiti": (-39.40, 177.30),
 "Whanganui": (-39.93, 175.05), "Rangitīkei": (-40.00, 175.60), "Palmerston North": (-40.35, 175.61), "Te Tai Hauāuru": (-39.60, 174.80),
 "Wairarapa": (-41.00, 175.60), "Ōtaki": (-40.75, 175.15), "Mana": (-41.13, 174.85), "Ōhāriu": (-41.22, 174.79),
 "Wellington Central": (-41.29, 174.78), "Rongotai": (-41.32, 174.81), "Hutt South": (-41.22, 174.90), "Rimutaka": (-41.12, 175.03),
 "Remutaka": (-41.12, 175.03),
 "Nelson": (-41.27, 173.28), "West Coast-Tasman": (-42.00, 171.70), "Kaikōura": (-42.00, 173.40), "Waimakariri": (-43.30, 172.55),
 "Christchurch Central": (-43.53, 172.64), "Christchurch East": (-43.51, 172.71), "Ilam": (-43.52, 172.57), "Wigram": (-43.55, 172.55),
 "Port Hills": (-43.58, 172.66), "Banks Peninsula": (-43.68, 172.85), "Selwyn": (-43.60, 172.20), "Rangitata": (-44.20, 171.25),
 "Waitaki": (-44.80, 170.40), "Dunedin North": (-45.85, 170.52), "Dunedin South": (-45.90, 170.48), "Dunedin": (-45.87, 170.50),
 "Taieri": (-45.95, 170.25), "Clutha-Southland": (-45.90, 168.90), "Southland": (-45.70, 168.40), "Invercargill": (-46.41, 168.35),
 "Te Tai Tonga": (-43.20, 171.80),
}
NORTH = [(-34.43, 172.68), (-34.90, 173.30), (-35.20, 174.10), (-35.80, 174.60), (-36.30, 174.80), (-36.85, 174.95),
         (-36.50, 175.50), (-37.00, 175.90), (-37.60, 176.20), (-37.95, 177.00), (-37.70, 178.55), (-38.70, 178.00),
         (-39.10, 177.90), (-39.50, 176.95), (-40.50, 176.60), (-40.90, 176.20), (-41.60, 175.30), (-41.35, 174.80),
         (-40.98, 174.95), (-40.47, 175.22), (-39.95, 174.98), (-39.60, 174.30), (-39.28, 173.75), (-39.05, 174.10),
         (-38.07, 174.80), (-37.80, 174.85), (-37.40, 174.70), (-37.05, 174.55), (-36.40, 174.10), (-35.90, 173.80),
         (-35.50, 173.35), (-35.20, 173.10), (-34.70, 172.90)]
SOUTH = [(-40.50, 172.70), (-41.27, 173.30), (-40.90, 173.80), (-41.73, 174.27), (-42.40, 173.70), (-43.30, 172.75),
         (-43.75, 173.10), (-43.90, 172.50), (-44.40, 171.30), (-45.10, 171.00), (-45.90, 170.70), (-46.45, 169.80),
         (-46.60, 168.35), (-46.20, 167.50), (-46.15, 166.60), (-44.60, 167.80), (-43.90, 169.00), (-42.70, 170.95),
         (-42.45, 171.20), (-41.75, 171.60), (-40.80, 172.20)]


def districts(label):
    """重跑 single_seats 的切法，記下每區勝者與位置。"""
    units = m.load(label)
    elect = {}
    with open(os.path.join(FOLDER, "資料", m.ELECTIONS[label]["file"]), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            elect[r["id"]] = r["electorate"]
    smd_n = m.hare_smd(units)
    out = []
    for land, n in smd_n.items():
        part_units = sorted([u for u in units if u[0] == land], key=lambda u: u[1])
        for part in m.cut(part_units, n):
            votes, la, lo, w = {}, 0.0, 0.0, 0.0
            for u in part:
                for c, v in u[5].items():
                    if c in m.POS:
                        votes[c] = votes.get(c, 0) + v
                e = elect[u[1].rstrip("ab")]
                lat, lon = C[e]
                la += lat * u[4]
                lo += lon * u[4]
                w += u[4]
            parties = [p for p in votes if votes[p] > 0]
            g = m.voter_groups(parties)
            wt = lambda s: votes.get(s, 0)
            finals = m._finals_for({p: votes[p] for p in parties}, MAP_K,
                                   lambda f: f[0] if len(f) == 1 else m.pairwise_winner(f, g, wt)[0], m.POS)
            win = finals[0] if len(finals) == 1 else m.pairwise_winner(finals, g, wt)[0]
            out.append((la / w, lo / w, win))
    return out


def draw(label, smd_total):
    pts = districts(label)
    units = m.load(label)
    want = {k: v for k, v in m.single_seats(units, m.hare_smd(units))[0].items() if v}
    path = os.path.join(OUT, "紐西蘭/一院議會制", "單一席次地圖", f"nz-smd-{label}-塊.png")
    cnt = figure(
        f"紐西蘭 {label} 得票套本制度：單一 {smd_total} 席的勝者（示意）",
        pts, (NORTH, SOUTH), (165.8, 179.0), (-47.0, -34.0), 41.0, m_colors,
        ((174.3, 175.3), (-37.2, -36.4), 0.035, "奧克蘭", [0.07, 0.56, 0.34, 0.30]),
        "色塊＝離各新選區中心最近的範圍（非真實邊界）；中心＝投票所所屬現行選區的近似中心，依有效票加權；海岸線為手描示意。毛利選區投票所散在各地，以該毛利選區大致中心代表。",
        path, step=0.22, legend_loc="lower right", figsize=(9, 11),
        main_res=(900, 1000), inset_res=(600, 480), legend_fs=12,
    )
    assert cnt == want, (label, cnt, want)
    return path, cnt


m_colors = {"綠黨": "#098137", "機會黨": "#00B4E4", "網路MANA": "#770000", "工黨": "#D82A20", "毛利黨": "#B2001C",
            "聯合未來": "#501557", "紐西蘭優先": "#000000", "國家黨": "#00529F", "保守黨": "#00AEEF", "行動黨": "#FDE401"}
os.makedirs(OUT, exist_ok=True)
for label in ("2023-10", "2020-10", "2017-09", "2014-09"):
    p, cnt = draw(label, m.SMD)
    print(p, cnt)
