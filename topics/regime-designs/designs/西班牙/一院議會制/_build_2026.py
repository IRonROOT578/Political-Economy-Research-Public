"""2026-11-29 提前大選（暫估）：逐省得票 × 2023-07 逐市鎮分布 → 資料/congreso-2026.csv。

    python -I _build_2026.py <resultados.json 路徑>

來源：politicaelectoral.com 的 `es/espana/generales-2026/resultados.json`（status final、99.99 % 開票、只含國內 CER，
標示來源為內政部）。官方暫定結果站 resultados.29neleccionesgenerales.es 本機連線回 403；內政部 infoelectoral 的
逐市鎮檔要等正式計票（12 月）後才上架。上架後改用 _build_classic.py 重建本檔。

做法（**省內均勻比例擺動**）：每省每黨 2026 得票，按該黨（或其基準欄）2023-07 在省內各市鎮的分布分下去：
    市鎮得票 = 2026 省得票 × 2023 市鎮基準欄得票 ÷ 2023 省基準欄得票
新黨的基準欄：Compromís（FV）、Podemos（PODE）、Adelante Andalucía（ADEL）用 SUMAR；SALF 用 VOX；
UPN–PP 聯合名單用 PP＋UPN；Teruel Existe、Soria ¡Ya! 用「地方」；UPC、Democracia 21 與各省未列出的小黨併入「其他」，
用 2023「其他」分布（該省 2023「其他」為 0 時用總票）。
所以**省總數是真的，省內分布是 2023 年的**；單一選區結果是暫估。
"""
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = ["", "alava", "albacete", "alicante", "almeria", "avila", "badajoz", "baleares", "barcelona", "burgos", "caceres",
        "cadiz", "castellon", "ciudad-real", "cordoba", "a-coruna", "cuenca", "girona", "granada", "guadalajara",
        "guipuzcoa", "huelva", "huesca", "jaen", "leon", "lleida", "la-rioja", "lugo", "madrid", "malaga", "murcia",
        "navarra", "ourense", "asturias", "palencia", "las-palmas", "pontevedra", "salamanca", "santa-cruz-de-tenerife",
        "cantabria", "segovia", "sevilla", "soria", "tarragona", "teruel", "toledo", "valencia", "valladolid", "vizcaya",
        "zamora", "zaragoza", "ceuta", "melilla"]
# 2026 黨 → (本夾欄, 2023 基準欄)
MAP = {"pp": ("PP", ("PP",)), "psoe": ("PSOE", ("PSOE",)), "vox": ("VOX", ("VOX",)), "sumar": ("SUMAR", ("SUMAR",)),
       "erc": ("ERC", ("ERC",)), "junts": ("JUNTS", ("JUNTS",)), "eh-bildu": ("BILDU", ("BILDU",)),
       "pnv": ("PNV", ("PNV",)), "bng": ("BNG", ("BNG",)), "cc": ("CC", ("CC",)), "upn": ("UPN", ("PP", "UPN")),
       "compromis": ("FV", ("SUMAR",)), "podemos": ("PODE", ("SUMAR",)), "adelante-andalucia": ("ADEL", ("SUMAR",)),
       "se-acabo-la-fiesta": ("SALF", ("VOX",)), "teruel-existe": ("地方", ("地方",)), "soria-ya": ("地方", ("地方",))}
COLS = ["PSOE", "PP", "VOX", "SUMAR", "ERC", "JUNTS", "BILDU", "PNV", "BNG", "CC", "UPN", "FV", "PODE", "ADEL", "SALF",
        "地方", "其他"]


def main(src):
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.load(open(src, encoding="utf-8"))
    rows = list(csv.DictReader(open(os.path.join(HERE, "資料", "congreso-2023.csv"), encoding="utf-8")))
    base = collections.defaultdict(collections.Counter)
    for r in rows:
        for c in ("PSOE", "PP", "VOX", "SUMAR", "ERC", "JUNTS", "BILDU", "PNV", "BNG", "CC", "UPN", "地方", "其他", "Cs", "CUP"):
            base[int(r["省碼"])][c] += int(r[c])
    out = {r["市鎮碼"]: collections.Counter() for r in rows}
    nat = collections.Counter()
    for prov in range(1, 53):
        p = d["provincias"][SLUG[prov]]
        assert p["counted_pct"] >= 99, SLUG[prov]
        targets = collections.Counter()
        for res in p["results"]:
            col, bcols = MAP.get(res["party"], ("其他", ("其他",)))
            targets[(col, bcols)] += res["votos"]
        listed = sum(targets.values())
        targets[("其他", ("其他",))] += p["validos"] - p["blancos"] - listed
        for (col, bcols), v in targets.items():
            tot = sum(base[prov][b] for b in bcols)
            if tot == 0:
                bcols, tot = tuple(base[prov]), sum(base[prov].values())
            for r in rows:
                if int(r["省碼"]) != prov:
                    continue
                share = sum(int(r[b]) for b in bcols if b in r) / tot
                out[r["市鎮碼"]][col] += v * share
            nat[col] += v
    path = os.path.join(HERE, "資料", "congreso-2026.csv")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省碼", "自治區碼", "市鎮碼", "市鎮", "經度", "緯度", "選舉人"] + COLS)
        for r in rows:
            c = out[r["市鎮碼"]]
            w.writerow([r["省碼"], r["自治區碼"], r["市鎮碼"], r["市鎮"], r["經度"], r["緯度"], r["選舉人"]]
                       + [round(c[k]) for k in COLS])
    t = sum(nat.values())
    print("有效票（不含空白）", t)
    print({c: (nat[c], round(100 * nat[c] / t, 2)) for c in COLS})


if __name__ == "__main__":
    main(sys.argv[1])
