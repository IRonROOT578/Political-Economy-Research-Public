"""印尼人民代表會議：選區層檔 → 資料/id-YYYY.csv。

來源：Indonesia Election Archive 的 DPRv2.csv（選區 × 政黨 × 候選人，含 2014、2019、2024）。
KPU 的 sirekap 這台機器連不上。檔案只到 84 個選區，沒有鄉鎮。原始檔不入庫。

    python -I _build_id.py
"""
import csv
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, *[".."] * 3, "_tmp_dl", "id", "DPRv2.csv"))
NAMED = {
    "PDIP": "鬥爭黨", "Golkar": "專業集團", "Gerindra": "大印尼", "Nasdem": "民族民主",
    "PKB": "民族覺醒", "PKS": "繁榮公正", "PAN": "國民使命", "Demokrat": "民主黨",
    "PPP": "建設統一", "PSI": "印尼團結",
}
REGION = {}
for p in ("ACEH", "SUMATERA UTARA", "SUMATERA BARAT", "RIAU", "KEPULAUAN RIAU", "JAMBI",
          "SUMATERA SELATAN", "BENGKULU", "LAMPUNG", "KEPULAUAN BANGKA BELITUNG"):
    REGION[p] = "蘇門答臘"
for p in ("KALIMANTAN BARAT", "KALIMANTAN SELATAN", "KALIMANTAN TENGAH", "KALIMANTAN TIMUR", "KALIMANTAN UTARA"):
    REGION[p] = "加里曼丹"
for p in ("SULAWESI BARAT", "SULAWESI SELATAN", "SULAWESI TENGAH", "SULAWESI TENGGARA", "SULAWESI UTARA", "GORONTALO"):
    REGION[p] = "蘇拉威西"
for p in ("BANTEN", "DKI JAKARTA", "JAWA BARAT"):
    REGION[p] = "西爪哇"
for p in ("JAWA TENGAH", "DAERAH ISTIMEWA YOGYAKARTA"):
    REGION[p] = "中爪哇"
REGION["JAWA TIMUR"] = "東爪哇"
for p in ("BALI", "NUSA TENGGARA BARAT", "NUSA TENGGARA TIMUR"):
    REGION[p] = "巴厘努沙"
for p in ("MALUKU", "MALUKU UTARA", "PAPUA", "PAPUA BARAT", "PAPUA BARAT DAYA",
          "PAPUA PEGUNUNGAN", "PAPUA SELATAN", "PAPUA TENGAH"):
    REGION[p] = "馬魯古巴布亞"


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    # (year, region, prov, dist) -> party -> [votes, seats]
    box = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    seen = set()
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            prov = row["PROV"].strip()
            if prov not in REGION:
                raise SystemExit("未知省 " + prov)
            year = int(row["YR"])
            dist = row["DIST_N"].strip()
            party = NAMED.get(row["PTY_N"].strip(), "其他")
            can = row["CAN"].strip()
            key = (year, dist, row["PTY_N"].strip(), can)
            if key in seen:
                continue
            seen.add(key)
            rec = box[(year, REGION[prov], prov, dist)][party]
            rec[0] = int(float(row["TPV"] or 0))
            rec[1] += int(float(row["SEATS"] or 0))
    os.makedirs(os.path.join(HERE, "資料"), exist_ok=True)
    for year in (2024, 2019, 2014):
        rows = [k for k in box if k[0] == year]
        parties = sorted({p for k in rows for p in box[k]},
                         key=lambda p: -sum(box[k][p][0] for k in rows))
        path = os.path.join(HERE, "資料", f"id-{year}.csv")
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["大區", "省", "選區", "檔案席次"] + parties)
            for year_, reg, prov, dist in sorted(rows, key=lambda k: (k[1], k[2], k[3])):
                votes = box[(year_, reg, prov, dist)]
                mag = sum(v[1] for v in votes.values())
                w.writerow([reg, prov, dist, mag] + [votes[p][0] if p in votes else 0 for p in parties])
        seats = defaultdict(int)
        for k in rows:
            for p, (votes, n) in box[k].items():
                seats[p] += n
        print(year, "選區", len(rows), "席", sum(seats.values()),
              {p: seats[p] for p in parties if seats[p]})


if __name__ == "__main__":
    main()
