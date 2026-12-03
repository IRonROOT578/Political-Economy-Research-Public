"""2018 聯邦眾議員得票（TSE votacao_partido_munzona_2018.zip）→ 資料/camara-2018.csv。

    python -I _build_tse2018.py <votacao_partido_munzona_2018.zip>

來源：https://cdn.tse.jus.br/estatistica/sead/odsele/votacao_partido_munzona/votacao_partido_munzona_2018.zip
只取 DS_CARGO＝Deputado Federal；政黨票＝QT_TOTAL_VOTOS_LEG_VALIDOS（名單票＋改計名單的候選人票）＋QT_VOTOS_NOMINAIS_VALIDOS。
單位與 camara-2026.csv 相同：2026 年拆成選舉區的大城市，2018 也逐選舉區；其他市鎮一個單位。
市鎮名稱與座標取自 camara-2026.csv（依 TSE 市碼）；2026 年才有的市鎮不影響，2018 年有而 2026 年沒有的記在輸出。
政黨用 2018 年當時的黨名（PSL、PR、DEM、PRB…），不併成後來的合併黨；小黨併「其他」。
"""
import collections
import csv
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = ["PSL", "PT", "PP", "MDB", "PSD", "PR", "PSB", "PRB", "DEM", "PSDB", "PDT", "SOLIDARIEDADE", "PODE",
        "PSOL", "PTB", "PC do B", "NOVO", "PPS", "PROS", "PSC", "AVANTE", "PATRI", "PHS", "PV", "REDE"]
RENAME = {"SOLIDARIEDADE": "SD", "PC do B": "PCdoB"}


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "camara-2026.csv"), encoding="utf-8")))
    geo, split = {}, set()
    for r in ref[1:]:
        geo[(r[0], int(r[1]))] = (r[3], r[4], r[5])
        if r[2] != "0":
            split.add((r[0], int(r[1])))
    votes = collections.defaultdict(collections.Counter)
    nat = collections.Counter()
    z = zipfile.ZipFile(path)
    for n in sorted(z.namelist()):
        if not n.endswith(".csv") or n.endswith(("_BR.csv", "_BRASIL.csv")):
            continue
        for row in csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin-1"), delimiter=";"):
            if row["DS_CARGO"] != "Deputado Federal":
                continue
            uf, mun = row["SG_UF"], int(row["CD_MUNICIPIO"])
            zona = int(row["NR_ZONA"]) if (uf, mun) in split else 0
            p = row["SG_PARTIDO"]
            p = RENAME.get(p, p) if p in KEEP else "其他"
            v = int(row["QT_TOTAL_VOTOS_LEG_VALIDOS"]) + int(row["QT_VOTOS_NOMINAIS_VALIDOS"])
            votes[(uf, mun, zona, row["NM_MUNICIPIO"])][p] += v
            nat[p] += v
    cols = [p for p, _ in nat.most_common() if p != "其他"] + ["其他"]
    miss = sorted({k[:2] + (k[3],) for k in votes if (k[0], k[1]) not in geo})
    with open(os.path.join(HERE, "資料", "camara-2018.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["州", "市碼", "選舉區", "名稱", "經度", "緯度", "有效票"] + cols)
        for k in sorted(votes):
            name, lon, lat = geo.get((k[0], k[1]), (k[3], "", ""))
            if not lon:                                   # 2026 年已不存在的市鎮：用同州第一個市鎮的座標
                name, lon, lat = k[3], *next(g for (uf, _), g in geo.items() if uf == k[0])[1:]
            w.writerow([k[0], k[1], k[2], name, lon, lat, sum(votes[k].values())] + [votes[k][c] for c in cols])
    tot = sum(nat.values())
    print("單位", len(votes), "有效票", tot, "2026 年對不到的市鎮", miss)
    for p, v in nat.most_common():
        print(p, v, round(100 * v / tot, 2))


if __name__ == "__main__":
    main(sys.argv[1])
