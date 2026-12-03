"""內政部 infoelectoral 眾議院逐市鎮檔（03 候選名單、05 市鎮總表、06 市鎮得票）→ 資料/congreso-YYYYMM.csv（經典大選）。

    python -I _build_classic.py <放 0302YYMM.DAT、0502YYMM.DAT、0602YYMM.DAT 的資料夾> <YYMM>

來源：GitHub JaimeObregon/infoelectoral 的 files/congreso/02YYYYMM_MUNI（官方站被 Cloudflare 擋，見 notes/資料下載心得.md）。
- 只取市鎮總計列（區碼 99）；市鎮碼 999（國外選民 CERA）排除，同其他屆。
- 選舉人用 05 的「選舉人（escrutinio）」欄。
- 政黨依 03 的全國彙總碼（各地同一黨的名單合成一格），再依 MAP 對到本夾的欄。
- 1996-03：HB 併入 BILDU 欄；地方＝安達魯西亞黨、瓦倫西亞聯盟、亞拉岡聯合。2004-03：Batasuna 被禁，Aralar 併入 BILDU 欄；
  地方＝安達魯西亞黨、亞拉岡聯合（CHA）、亞拉岡黨（PAR）；NaBai（納瓦拉是）獨立一欄。
- 座標取 congreso-2023.csv 同一市鎮碼；之後合併或新設而對不到的，用同省市鎮平均座標（只用來排地理順序）。
"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 全國彙總碼 → 本夾欄
MAP = {
    "1111": {"000128": "PP", "000137": "PSOE", "000088": "IU", "000168": "UPyD", "000026": "CiU", "000003": "BILDU",
             "000054": "PNV", "000061": "PNV", "000045": "ERC", "000014": "BNG", "000024": "CC", "000012": "COMPROMIS",
             "000060": "FAC", "000106": "地方", "000132": "地方"},
    "8210": {"000077": "PSOE", "000005": "AP", "000081": "UCD", "000055": "PCE", "000018": "CiU", "000015": "CDS",
             "000020": "PNV", "000034": "BILDU", "000026": "ERC", "000021": "EE", "000071": "地方"},
    "9603": {"000108": "PSOE", "000091": "PP", "000041": "IU", "000015": "CiU", "000022": "PNV", "000010": "CC",
             "000009": "BNG", "000036": "BILDU", "000025": "ERC", "000021": "EA", "000068": "地方", "000124": "地方",
             "000014": "地方"},
    "0403": {"000146": "PSOE", "000130": "PP", "000070": "IU", "000033": "CiU", "000041": "ERC", "000036": "PNV",
             "000017": "CC", "000015": "BNG", "000098": "地方", "000027": "地方", "000103": "地方", "000035": "EA",
             "000094": "NaBai", "000008": "BILDU"},
}
COLS = {"1111": ["PSOE", "PP", "IU", "UPyD", "CiU", "BILDU", "PNV", "ERC", "BNG", "CC", "COMPROMIS", "FAC", "地方", "其他"],
        "8210": ["PSOE", "AP", "UCD", "PCE", "CiU", "CDS", "PNV", "BILDU", "ERC", "EE", "地方", "其他"],
        "9603": ["PSOE", "PP", "IU", "CiU", "PNV", "CC", "BNG", "BILDU", "ERC", "EA", "地方", "其他"],
        "0403": ["PSOE", "PP", "IU", "CiU", "ERC", "PNV", "CC", "BNG", "EA", "NaBai", "BILDU", "地方", "其他"]}


def main(d, ym):
    sys.stdout.reconfigure(encoding="utf-8")
    cols, mp = COLS[ym], MAP[ym]
    nat_code = {}
    for line in open(os.path.join(d, f"0302{ym}.DAT"), encoding="latin-1"):
        nat_code[line[8:14]] = line[226:232]
    meta = {}
    for line in open(os.path.join(d, f"0502{ym}.DAT"), encoding="latin-1"):
        if line[16:18] != "99" or line[13:16] == "999":
            continue
        meta[line[11:16]] = (int(line[11:13]), int(line[9:11]), line[18:118].strip(), int(line[149:157]))
    votes = collections.defaultdict(collections.Counter)
    for line in open(os.path.join(d, f"0602{ym}.DAT"), encoding="latin-1"):
        if line[14:16] != "99" or line[11:14] == "999":
            continue
        votes[line[9:14]][mp.get(nat_code[line[16:22]], "其他")] += int(line[22:30])
    ref = {r[2]: (r[4], r[5]) for r in list(csv.reader(open(os.path.join(HERE, "資料", "congreso-2023.csv"), encoding="utf-8")))[1:]}
    prov_xy = collections.defaultdict(list)
    for k, (x, y) in ref.items():
        prov_xy[int(k[:2])].append((float(x), float(y)))
    miss = []
    nat = collections.Counter()
    out = os.path.join(HERE, "資料", f"congreso-{19 if ym[:2] > '50' else 20}{ym}.csv")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省碼", "自治區碼", "市鎮碼", "市鎮", "經度", "緯度", "選舉人"] + cols)
        for k in sorted(meta):
            prov, ccaa, name, cens = meta[k]
            if k in ref:
                x, y = ref[k]
            else:
                miss.append(k)
                xy = prov_xy[prov]
                x, y = f"{sum(a for a, _ in xy) / len(xy):.4f}", f"{sum(b for _, b in xy) / len(xy):.4f}"
            w.writerow([prov, ccaa, k, name, x, y, cens] + [votes[k][c] for c in cols])
            nat.update(votes[k])
    t = sum(nat.values())
    print("市鎮", len(meta), "有效票（不含空白）", t, "座標對不到", len(miss), miss[:10])
    print({c: (nat[c], round(100 * nat[c] / t, 2)) for c in cols})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
