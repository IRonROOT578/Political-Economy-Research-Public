"""維基 2019 Greek parliamentary election 的 By region 表（每黨 %、± 兩欄）→ 資料/gr-2019-07.csv（經典大選）。

    python -I _parse_wiki2019.py <2019_Greek_parliamentary_election.wiki>

2019 年已是現行 59 個選區（雅典 B 分成 B1–B3）；居民與現行席次取自 資料/gr-2023-06.csv（同一套選區，2021 普查）。
政黨：ND、SYRIZA、KINAL（變革運動，2022 改回 PASOK 名稱，放 PASOK 欄）、KKE、EL、MERA25、XA（金色黎明）、PE。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTIES = ["ND", "SYRIZA", "PASOK", "KKE", "EL", "MERA25", "XA", "PE"]   # 表頭順序（KINAL → PASOK）
ALIAS = {"Aetolia-Akarnania": "Aetolia-Acarnania", "Arkadia": "Arcadia"}


def clean(c):
    c = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", c)
    c = re.sub(r"\{\{[^{}]*\}\}", "", c)
    if re.match(r'\s*(style|align|rowspan|colspan)=', c) and "|" in c:
        c = c.split("|", 1)[1]
    return re.sub(r"\[\[([^|\]]*\|)?([^\]]*)\]\]", r"\2", c).replace("'''", "").strip()


def main(wiki):
    sys.stdout.reconfigure(encoding="utf-8")
    meta = {r[0]: (r[1], r[2]) for r in list(csv.reader(open(os.path.join(HERE, "資料", "gr-2023-06.csv"), encoding="utf-8")))[1:]}
    t = open(wiki, encoding="utf-8").read()
    i = t.index("{|", re.search(r"=+ *By region *=+", t).start())
    j = t.index("|}", i)
    out, miss = [], []
    for block in t[i:j].split("|-"):
        line = " ".join(l for l in block.strip().splitlines() if l.startswith("|") and not l.startswith("|+"))
        if not line:
            continue
        cells = [clean(x) for x in line[1:].split("||")]
        name = ALIAS.get(cells[0], cells[0])
        if name not in meta:
            if name and not name.startswith(("%", "Total", "Greece")):
                miss.append(name)
            continue
        vals = cells[1::2][:len(PARTIES)]                   # %、± 交錯，取 %
        pct = [float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else 0.0 for v in vals] + [0.0] * (len(PARTIES) - len(vals))
        out.append([name, *meta[name]] + pct)
    with open(os.path.join(HERE, "資料", "gr-2019-07.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["選區", "居民2021", "現行席次"] + PARTIES)
        w.writerows(out)
    print(len(out), "選區；對不上：", miss, "；缺：", sorted(set(meta) - {r[0] for r in out}))
    res = sum(int(r[1]) for r in out)
    print({p: round(sum(int(r[1]) * r[3 + k] for r in out) / res, 2) for k, p in enumerate(PARTIES)})


if __name__ == "__main__":
    main(sys.argv[1])
