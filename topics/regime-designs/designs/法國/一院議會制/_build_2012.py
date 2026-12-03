"""內政部 2012 國會選舉第一輪逐投票所（LG12_Bvot_T1T2.txt）→ 資料/legis-2012.csv（經典大選，政黨層級）。

    python -I _build_2012.py <LG12_Bvot_T1T2.txt>

來源：data.gouv.fr「Elections législatives 2012 – Résultats par bureaux de vote」（只取第一輪）。
2012 年的選區界線與 2022 年相同（2010 年重劃），所以和 2022、2024 一樣加總成「市鎮 × 選區」單位，座標取 legis-2022.csv 同一市鎮；
之後併成新市鎮、對不到的（約 1,800 個）用同選區市鎮的平均座標（只用來排地理順序）。
與 2017、2022 不同：2012 年左派由社會黨主導（左陣線只有約 7%），用 2024 歐洲議會比例拆陣營會嚴重失真，
所以這裡直接把候選人政治色彩（nuance）對到本夾的政黨：
  FN→國民聯盟系；EXD→收復黨；FG（左陣線）→不屈法國系；SOC、RDG、DVG→社會黨系；VEC（歐洲生態綠黨）→生態派；
  CEN（民主運動）、ALLI（中間聯盟）→復興系；UMP、NCE（新中間）、PRV（激進黨）、DVD→共和黨系；EXG→各類極左；ECO、REG、AUT→其他。
"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NUANCE = {"FN": "國民聯盟系", "EXD": "收復黨", "FG": "不屈法國系", "SOC": "社會黨系", "RDG": "社會黨系", "DVG": "社會黨系",
          "VEC": "生態派", "CEN": "復興系", "ALLI": "復興系", "UMP": "共和黨系", "NCE": "共和黨系", "PRV": "共和黨系",
          "DVD": "共和黨系", "EXG": "各類極左"}
COLS = ["各類極左", "不屈法國系", "社會黨系", "生態派", "復興系", "共和黨系", "國民聯盟系", "收復黨", "其他"]
Z = {"ZA": "971", "ZB": "972", "ZC": "973", "ZD": "974", "ZM": "976", "ZN": "988", "ZP": "987", "ZS": "975", "ZW": "986"}


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    geo, circ_xy = {}, collections.defaultdict(list)
    for r in list(csv.reader(open(os.path.join(HERE, "資料", "legis-2022.csv"), encoding="utf-8")))[1:]:
        geo.setdefault(r[2], (r[3], r[4]))
        if r[1].isdigit():
            circ_xy[(r[0], int(r[1]))].append((float(r[3]), float(r[4])))
    units = collections.defaultdict(collections.Counter)
    ins = {}
    with open(path, encoding="latin-1") as f:
        for line in f:
            if line.startswith("--") or not line.strip():
                continue
            c = line.rstrip("\n").split(";")
            if c[0] != "1":
                continue
            d, com, circ, bv = c[1], c[2], c[4], c[6]
            if d in Z:
                dep, key = Z[d], "97" + com if d in ("ZA", "ZB", "ZC", "ZD", "ZM") else d + com
            elif d in ("ZX", "ZZ"):
                dep, key = d, d + com
            else:
                dep, key = d.lstrip("0"), d.zfill(2) + com
            u = (dep, int(circ), key)
            units[u][NUANCE.get(c[13], "其他")] += int(c[14])
            ins[(u, bv)] = int(c[7])
    reg = collections.Counter()
    for (u, _), n in ins.items():
        reg[u] += n
    miss = set()
    nat = collections.Counter()
    with open(os.path.join(HERE, "資料", "legis-2012.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省", "選區", "市鎮", "經度", "緯度", "選舉人"] + COLS)
        for u in sorted(units, key=lambda x: (x[0], x[1], x[2])):
            lon, lat = geo.get(u[2], (None, None))
            if lon is None:                               # 2012 後併入新市鎮：用同選區 2022 市鎮的平均座標（只用來排順序）
                miss.add(u[2])
                xy = circ_xy.get((u[0], u[1]), [(0.0, 0.0)])
                lon, lat = f"{sum(x for x, _ in xy) / len(xy):.4f}", f"{sum(y for _, y in xy) / len(xy):.4f}"
            w.writerow([u[0], u[1], u[2], lon, lat, reg[u]] + [units[u][c] for c in COLS])
            nat.update(units[u])
    t = sum(nat.values())
    print("單位", len(units), "有效票", t, "座標對不到的市鎮", len(miss))
    print({c: (nat[c], round(100 * nat[c] / t, 2)) for c in COLS})


if __name__ == "__main__":
    main(sys.argv[1])
