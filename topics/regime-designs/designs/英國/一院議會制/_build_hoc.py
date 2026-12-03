"""下議院圖書館的逐選區大選結果 → ge-197402.csv、ge-1983.csv、ge-1997.csv、ge-2015.csv（格式同 ge-2019.csv）。

    python -I _build_hoc.py <1918-2019election_results.csv> <HoC-GE2015-results-by-constituency.csv>

來源：House of Commons Library CBP-8647「General election results from 1918 to 2019」（1974 年 2 月、1983、1997），
CBP-7186「General Election 2015: full results and analysis」（2015，分列 UKIP、綠黨、北愛各黨）。
- 1974、1983、1997：檔內只分保守、自由（1983 為社民自由聯盟、1997 為自民黨）、工黨、民族黨、其他。民族黨在蘇格蘭記 SNP、
  在威爾斯記 PC；公投黨（1997）等都在「其他」。北愛爾蘭各黨不分列，沿用 ge-2019.csv 的北愛 18 區。
- 2015：UKIP 記 Reform（同一政治勢力的前身），APNI 記 Alliance。
- 座標：2015 與 2019 同一套選區界線，依名稱取 ge-2019.csv 的座標；1983、1997 的選區依名稱對到 2019 年的選區
  （先完全相同，再取同地區最相近的名稱），對不上的用該地區座標平均。只用來排出地理順序。
"""
import csv
import difflib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = {"North East": "NE", "North West": "NW", "Yorkshire and The Humber": "YTH", "Yorkshire and the Humber": "YTH", "Yorkshire & The Humber": "YTH",
          "East Midlands": "EM", "West Midlands": "WM", "East": "E", "Eastern": "E", "East of England": "E",
          "London": "LND", "South East": "SE", "South West": "SW", "Wales": "Wales", "Scotland": "Scotland",
          "Northern Ireland": "Northern Ireland"}
COLS = ["Con", "Lab", "LD", "Green", "Reform", "DUP", "SF", "Alliance", "SDLP", "UUP", "SNP", "PC", "其他"]


def norm(s):
    s = s.lower().replace("&", "and")
    return re.sub(r"[^a-z]", "", s)


def main(hoc, ge15):
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "ge-2019.csv"), encoding="utf-8")))[1:]
    coord = {norm(r[1]): (r[0], float(r[2]), float(r[3])) for r in ref}
    by_reg = {}
    for r in ref:
        by_reg.setdefault(r[0], []).append(r)
    ni = [r for r in ref if r[0] == "Northern Ireland"]
    stats = {}

    def place(name, reg):
        k = norm(name)
        if k in coord:
            return coord[k][1], coord[k][2], "同名"
        cands = [norm(r[1]) for r in by_reg.get(reg, [])]
        m = difflib.get_close_matches(k, cands, n=1, cutoff=0.6)
        if m:
            return coord[m[0]][1], coord[m[0]][2], "近名"
        rs = by_reg.get(reg, ref)
        return sum(float(r[2]) for r in rs) / len(rs), sum(float(r[3]) for r in rs) / len(rs), "地區平均"

    def write(year, rows):
        with open(os.path.join(HERE, "資料", f"ge-{year}.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["地區", "選區", "經度", "緯度", "有效票"] + COLS)
            w.writerows(rows)
        v = sum(r[4] for r in rows)
        tot = {c: sum(r[5 + i] for r in rows) for i, c in enumerate(COLS)}
        print(year, "選區", len(rows), "有效票", v, {c: round(100 * x / v, 1) for c, x in tot.items() if x}, stats.get(year, ""))

    num = lambda x: int(float(x)) if x and x.strip() not in ("", "-1") else 0
    src = list(csv.DictReader(open(hoc, encoding="latin-1")))
    for year in ("1974F", "1983", "1997"):
        out, cnt = [], {"同名": 0, "近名": 0, "地區平均": 0}
        for r in src:
            if r["election"] != year:
                continue
            reg = REGION.get(r["country/region"].strip())
            if reg is None or reg == "Northern Ireland":
                continue
            name = r["constituency_name"].strip()
            v = {c: 0 for c in COLS}
            v["Con"], v["LD"], v["Lab"] = num(r["con_votes"]), num(r["lib_votes "]), num(r["lab_votes"])
            v["SNP" if reg == "Scotland" else "PC"] += num(r["natSW_votes"])
            v["其他"] = num(r["oth_votes"])
            lon, lat, how = place(name, reg)
            cnt[how] += 1
            out.append([reg, name, round(lon, 5), round(lat, 5), sum(v.values())] + [v[c] for c in COLS])
        stats[year] = cnt
        out += [[r[0], r[1], r[2], r[3], int(r[4])] + [int(x) for x in r[5:]] for r in ni]   # 北愛沿用 2019
        write(year.replace("F", "02"), out)
    out, cnt = [], {"同名": 0, "近名": 0, "地區平均": 0}
    for r in csv.DictReader(open(ge15, encoding="latin-1")):
        reg = REGION.get(r["Region name"].strip() if r["Region name"].strip() else r["Country name"].strip())
        if reg is None:
            reg = REGION.get(r["Country name"].strip())
        name = r["Constituency name"].strip()
        v = {c: 0 for c in COLS}
        for a, b in (("Con", "Con"), ("Lab", "Lab"), ("LD", "LD"), ("UKIP", "Reform"), ("Green", "Green"), ("SNP", "SNP"),
                     ("PC", "PC"), ("DUP", "DUP"), ("SF", "SF"), ("SDLP", "SDLP"), ("UUP", "UUP"), ("APNI", "Alliance"),
                     ("All other candidates", "其他")):
            v[b] += num(r[a])
        lon, lat, how = place(name, reg)
        cnt[how] += 1
        out.append([reg, name, round(lon, 5), round(lat, 5), sum(v.values())] + [v[c] for c in COLS])
    stats["2015"] = cnt
    write("2015", out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], sys.argv[2])
