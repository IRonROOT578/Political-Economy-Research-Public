"""2021 第二院選舉逐投票所名單票 → 資料/tk-2021.csv（經典大選）。

    python -I _build_tk2021.py <Verkiezingsuitslagen Tweede Kamer 2021 (CSV formaat).zip>

來源：data.overheid.nl「Verkiezingsuitslag Tweede Kamer 2021」的 CSV 版（Kiesraad EML 檔整理，TK2021_Stemmen_Per_Lijst_Per_Stembureau.csv；
檔內說明：研究用整理，不是官方結果）。單位同 tk-2023.csv：市鎮 × 郵遞區前 4 碼（PC4）。
- 沒填郵遞區的投票所（約 15% 的票）放到同市鎮已知投票所 PC4 的中位數。
- 省：先依 PC4 對 tk-2023.csv，對不到再依市鎮碼（2022、2023 年合併的市鎮靠 PC4 對得上）。
- 海外郵寄票不在此檔：第二列的「海外與加勒比」填 0（模型 load() 跳過第二列）。
- 2021 年 PvdA、GL 分開參選，各自一欄；BIJ1 等小黨併「其他」。
"""
import collections
import csv
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTY = {"VVD": "VVD", "D66": "D66", "PVV (Partij voor de Vrijheid)": "PVV", "CDA": "CDA", "SP (Socialistische Partij)": "SP",
         "Partij van de Arbeid (P.v.d.A.)": "PvdA", "GROENLINKS": "GL", "Forum voor Democratie": "FvD", "Partij voor de Dieren": "PvdD",
         "ChristenUnie": "CU", "Volt": "Volt", "JA21": "JA21", "Staatkundig Gereformeerde Partij (SGP)": "SGP", "DENK": "DENK",
         "50PLUS": "50PLUS", "BBB": "BBB"}
COLS = ["VVD", "D66", "PVV", "CDA", "SP", "PvdA", "GL", "FvD", "PvdD", "CU", "Volt", "JA21", "SGP", "DENK", "50PLUS", "BBB", "其他"]


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "tk-2023.csv"), encoding="utf-8")))[2:]
    prov_pc = {int(r[3]): r[0] for r in ref}
    prov_gm = {int(r[1]): r[0] for r in ref}
    z = zipfile.ZipFile(path)
    sb = collections.defaultdict(collections.Counter)
    meta = {}
    for row in csv.DictReader(io.TextIOWrapper(z.open("TK2021_Stemmen_Per_Lijst_Per_Stembureau.csv"), encoding="utf-8-sig"), delimiter=";"):
        k = (int(row["GemeenteCode"]), row["StembureauCode"])
        sb[k][PARTY.get(row["PartijNaam"], "其他")] += int(row["AantalStemmen"] or 0)
        pc = row["Postcode"].strip()[:4]
        meta[k] = (row["GemeenteNaam"], int(pc) if pc.isdigit() else None)
    known = collections.defaultdict(list)
    for (gm, _), (_, pc) in meta.items():
        if pc:
            known[gm].append(pc)
    units = collections.defaultdict(collections.Counter)
    names, nopc, miss = {}, 0, set()
    for k, v in sb.items():
        gm = k[0]
        name, pc = meta[k]
        if pc is None:
            nopc += sum(v.values())
            pcs = sorted(known.get(gm, []))
            pc = pcs[len(pcs) // 2] if pcs else 0
        prov = prov_pc.get(pc) or prov_gm.get(gm)
        if prov is None:
            miss.add((gm, name))
            continue
        units[(prov, gm, name, pc)].update(v)
    nat = collections.Counter()
    with open(os.path.join(HERE, "資料", "tk-2021.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省", "市鎮碼", "市鎮", "郵遞區", "有效票"] + COLS)
        w.writerow(["海外與加勒比", 0, "海外選民與加勒比荷蘭（2021 檔無，填 0）", "", 0] + [0] * len(COLS))
        for (prov, gm, name, pc), v in sorted(units.items(), key=lambda x: (x[0][0], x[0][3], x[0][1])):
            w.writerow([prov, gm, name, pc, sum(v.values())] + [v[c] for c in COLS])
            nat.update(v)
    t = sum(nat.values())
    print("單位", len(units), "投票所", len(sb), "有效票", t, "無郵遞區票", nopc, "對不到省", miss)
    print({c: (nat[c], round(100 * nat[c] / t, 2)) for c in COLS})


if __name__ == "__main__":
    main(sys.argv[1])
