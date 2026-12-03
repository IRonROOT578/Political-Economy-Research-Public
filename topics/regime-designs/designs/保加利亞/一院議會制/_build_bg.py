"""保加利亞國民議會選舉逐投票所（section）名單票 → 資料/bg-YYYY.csv。

來源：GitHub dimitarivanov/bulgarian-elections-opendata（CIK 公開資料的標準化版本；data/YYYYMMDD/31_sections.csv、
51_votes_combined.csv）。CIK 網站（results.cik.bg）本機連線回 403，改用此鏡像。原始檔不入庫。

    python -I _build_bg.py 2024 <31_sections.csv> <51_votes_combined.csv>

- 票數＝紙本票＋機器票（machine_votes）。「都不支持」（999）與小黨併入「其他」，與模型的全國情境一致。
- 區：依選區（RIK）對到 7 個複數選區（NUTS-2 規劃區，索非亞市 23–25 單獨）；國外（32）記「國外」，模型依 01 §2.5 處理。
- 列順序：區內依投票所座標的 Hilbert 序（沒有座標的放區尾，依投票所代碼），單一選區依此順序連續切。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = {"01": "西南", "10": "西南", "14": "西南", "26": "西南",
          "02": "東南", "21": "東南", "27": "東南", "31": "東南",
          "03": "東北", "08": "東北", "28": "東北", "30": "東北",
          "04": "北中", "07": "北中", "18": "北中", "19": "北中", "20": "北中",
          "05": "西北", "06": "西北", "11": "西北", "12": "西北", "15": "西北",
          "09": "南中", "13": "南中", "16": "南中", "17": "南中", "22": "南中", "29": "南中",
          "23": "索非亞市", "24": "索非亞市", "25": "索非亞市", "32": "國外"}
PARTY = {"100": "GERB", "125": "PP–DB", "120": "復興", "130": "DPS", "110": "社會黨", "140": "APS",
         "115": "ITN", "165": "MECh", "150": "Velichie"}
ORDER = ["GERB", "PP–DB", "復興", "DPS", "社會黨", "APS", "ITN", "MECh", "Velichie", "其他"]


def hilbert(x, y, n=1 << 16):
    """(x, y) ∈ [0, n) 的 Hilbert 序。"""
    d, s = 0, n >> 1
    while s:
        rx = 1 if x & s else 0
        ry = 1 if y & s else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        s >>= 1
    return d


def main():
    year, sec_path, vote_path = sys.argv[1], sys.argv[2], sys.argv[3]
    sec = {r["section_id"]: r for r in csv.DictReader(open(sec_path, encoding="utf-8"), delimiter=";")}
    votes = {}
    for r in csv.DictReader(open(vote_path, encoding="utf-8"), delimiter=";"):
        v = int(r["paper_votes"] or 0) + int(r["machine_votes"] or 0)
        if v:
            d = votes.setdefault(r["section_id"], {})
            p = PARTY.get(r["participant_code"], "其他")
            d[p] = d.get(p, 0) + v
    rows = []
    for sid, d in votes.items():
        s = sec.get(sid, {})
        rik = sid[:2]
        clamp = lambda v: min(65535, max(0, int(v)))
        try:
            if rik == "32":
                raise ValueError   # 國外投票所：不排座標
            lon, lat = float(s.get("longitude") or ""), float(s.get("latitude") or "")
            key = (0, hilbert(clamp((lon - 22.3) / 6.4 * 65535), clamp((lat - 41.2) / 3.1 * 65535)))
        except ValueError:
            lon = lat = ""
            key = (1, int(sid))
        rows.append((REGION[rik], rik, s.get("municipality", ""), sid, lon, lat, d, key))
    rows.sort(key=lambda r: (r[0], r[7]))
    out = os.path.join(HERE, "資料", f"bg-{year}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["區", "選區", "市鎮", "投票所", "經度", "緯度", "有效票"] + ORDER)
        for r in rows:
            w.writerow(list(r[:6]) + [sum(r[6].values())] + [r[6].get(p, 0) for p in ORDER])
    tot = {p: sum(r[6].get(p, 0) for r in rows) for p in ORDER}
    s = sum(tot.values())
    sys.stdout.reconfigure(encoding="utf-8")
    print(out, len(rows), "投票所；", "、".join(f"{p} {100 * v / s:.2f}" for p, v in tot.items()))


if __name__ == "__main__":
    main()
