"""2017-10 眾議院（最高行政法院判決後的確定結果）逐投票區名單票 → 資料/ps-2017.csv；2013-10 同法 → 資料/ps-2013.csv。

    python -I _build_ps2017.py <PS2017data20171122_csv.zip>
    python -I _build_ps2017.py <PS2013_data_20230224_csv.zip> 2013

2013 來源：volby.gov.cz/opendata/ps2013（PS2013_data_20230224_csv.zip 的 csv/pst4p.csv；政黨編號見同頁 PS2013_reg 的 psrkl.csv）：
1 ČSSD、20 ANO、21 KSČM、4 TOP 09、6 ODS、17 Úsvit、11 KDU-ČSL、23 SZ、3 Piráti、2 Svobodní；其餘併「其他」。

來源：volby.gov.cz/opendata/ps2017nss（PS2017data20171122_csv.zip 的 pst4p.csv：投票區 × 政黨票）。
政黨編號（psrkl.csv）：21 ANO、1 ODS、15 Piráti、29 SPD、8 KSČM、4 ČSSD、24 KDU-ČSL、20 TOP 09、7 STAN；其餘併「其他」。
州與座標沿用 資料/ps-2021.csv 同一市鎮碼（OBEC）；2021 年沒有的市鎮碼（海外等）記「海外」或印出。
輸出欄位同 ps-2021.csv：州、市鎮碼、投票區、經度、緯度、有效票、各黨。
"""
import collections
import csv
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTY = {21: "ANO", 1: "ODS", 15: "Piráti", 29: "SPD", 8: "KSČM", 4: "ČSSD", 24: "KDU", 20: "TOP09", 7: "STAN"}
# 2021 年已不存在的市鎮碼：縣（OKRES）→（州, 縣城座標）
EXTRA = {"5101": ("利貝雷茨", "14.5372", "50.6855")}   # Česká Lípa 縣
COLS = ["ANO", "ODS", "Piráti", "SPD", "KSČM", "ČSSD", "KDU", "TOP09", "STAN", "其他"]
PARTY13 = {1: "ČSSD", 20: "ANO", 21: "KSČM", 4: "TOP09", 6: "ODS", 17: "Úsvit", 11: "KDU", 23: "SZ", 3: "Piráti", 2: "Svobodní"}
COLS13 = ["ČSSD", "ANO", "KSČM", "TOP09", "ODS", "Úsvit", "KDU", "SZ", "Piráti", "Svobodní", "其他"]


def main(path, year="2017"):
    party, cols = (PARTY13, COLS13) if year == "2013" else (PARTY, COLS)
    sys.stdout.reconfigure(encoding="utf-8")
    ref = {}
    abroad_ref = set()
    for r in list(csv.reader(open(os.path.join(HERE, "資料", "ps-2021.csv"), encoding="utf-8")))[1:]:
        ref.setdefault(int(r[1]), (r[0], r[3], r[4]))
        if r[0] == "海外":
            abroad_ref.add(int(r[1]))
    z = zipfile.ZipFile(path)
    votes = collections.defaultdict(collections.Counter)
    name = next(n for n in z.namelist() if n.split("/")[-1] == "pst4p.csv")
    for row in csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8"), delimiter=";"):
        key = (int(row["OBEC"]), int(row["OKRSEK"]), row["OKRES"])
        votes[key][party.get(int(row["KSTRANA"]), "其他")] += int(row["POC_HLASU"])
    nat, miss, out = collections.Counter(), collections.Counter(), []
    # 2021 年拆成市區碼的大城（2013 用全市碼）：同縣（OKRES）其他市鎮的州與平均座標
    by_okres = collections.defaultdict(list)
    for (obec, okr, okres) in votes:
        if obec in ref and ref[obec][0] != "海外":
            by_okres[okres].append(ref[obec])
    okres_ref = {k: (v[0][0], f"{sum(float(x[1]) for x in v) / len(v):.4f}", f"{sum(float(x[2]) for x in v) / len(v):.4f}")
                 for k, v in by_okres.items()}
    for (obec, okr, okres), v in votes.items():
        reg = ref.get(obec) or EXTRA.get(okres) or (okres_ref.get(okres) if year == "2013" else None)
        if reg is None:
            if okres == "9999" or okres == "" or obec >= 999000:
                reg = ("海外", "0", "0")
            else:
                miss[(okres, obec)] += sum(v.values())
                continue
        out.append([reg[0], obec, okr, reg[1], reg[2], sum(v.values())] + [v[c] for c in cols])
        nat.update(v)
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    with open(os.path.join(HERE, "資料", f"ps-{year}.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["州", "市鎮碼", "投票區", "經度", "緯度", "有效票"] + cols)
        w.writerows(out)
    tot = sum(nat.values())
    print("投票區", len(out), "有效票", tot, "海外列", sum(1 for r in out if r[0] == "海外"))
    print("對不到 2021 市鎮碼（未輸出）", len(miss), sum(miss.values()), list(miss)[:10])
    for c in cols:
        print(c, nat[c], round(100 * nat[c] / tot, 2))


if __name__ == "__main__":
    main(*sys.argv[1:3])
