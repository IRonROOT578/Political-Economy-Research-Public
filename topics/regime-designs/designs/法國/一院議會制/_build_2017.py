"""內政部 2017 國會選舉第一輪逐選區結果（Leg_2017_Resultats_T1_c.xlsx，577 區）→ 資料/legis-2017.csv（經典大選）。

    python -I _build_2017.py <Leg_2017_Resultats_T1_c.xlsx>

政治色彩 nuance 併成 7 群：REM、MDM→中；LR、UDI、DVD→共；FN→國；DLF、EXD→右；FI、SOC、COM、ECO、RDG、DVG→左；
EXG→極；其餘→他。2017 年左派各黨分開參選（還沒有 NUPES），這裡仍併成一群，由參選方層決定是否共同提名。
選區界線與 2022 年相同；座標取 2022 年同選區各市鎮的平均，只用來排地理順序。單位是選區，比 2022、2024 粗。
"""
import collections, csv, os, sys
from openpyxl import load_workbook
HERE = os.path.dirname(os.path.abspath(__file__))
M = {**dict.fromkeys(["REM", "MDM"], "中"), **dict.fromkeys(["LR", "UDI", "DVD"], "共"), "FN": "國",
     **dict.fromkeys(["DLF", "EXD"], "右"), **dict.fromkeys(["FI", "SOC", "COM", "ECO", "RDG", "DVG"], "左"), "EXG": "極"}
COLS = ["國", "左", "中", "共", "右", "極", "他"]
Z = {"ZA": "971", "ZB": "972", "ZC": "973", "ZD": "974", "ZM": "976", "ZN": "988", "ZP": "987", "ZS": "975", "ZW": "986"}   # ZX（聖巴瑟米／聖馬丁）、ZZ（海外選民）沿用 2022 的寫法


def main(src):
    xy = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(HERE, "資料", "legis-2022.csv"), encoding="utf-8")):
        xy[(r["省"], r["選區"])].append((float(r["經度"]), float(r["緯度"])))
    ws = load_workbook(src, read_only=True, data_only=True)["Circo. leg. T1"]
    rows = list(ws.iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if r and r[0] and str(r[0]).startswith("Code du d"))
    out = []
    for r in rows[hi + 1:]:
        if not r or r[0] is None:
            continue
        d = str(r[0]).strip()
        d = Z.get(d, d.lstrip("0") or "0")
        c = str(int(r[2]))
        v = collections.Counter()
        i = 18
        while i + 5 < len(r) and r[i] is not None:
            v[M.get(str(r[i + 4]).strip(), "他")] += int(r[i + 5] or 0)
            i += 9
        pts = xy.get((d, c)) or [(0.0, 0.0)]
        lon = sum(p[0] for p in pts) / len(pts); lat = sum(p[1] for p in pts) / len(pts)
        out.append([d, c, f"{d}-{c}", round(lon, 4), round(lat, 4), int(r[4] or 0)] + [v.get(g, 0) for g in COLS])
    with open(os.path.join(HERE, "資料", "legis-2017.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["省", "選區", "市鎮", "經度", "緯度", "選舉人"] + COLS); w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8")
    tot = {g: sum(x[6 + j] for x in out) for j, g in enumerate(COLS)}; t = sum(tot.values())
    print("選區", len(out), "有效票", t, {g: round(100 * n / t, 1) for g, n in tot.items()}, "無座標", sum(1 for x in out if x[3] == 0))


if __name__ == "__main__":
    main(sys.argv[1])
