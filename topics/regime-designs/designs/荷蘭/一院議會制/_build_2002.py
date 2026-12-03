"""CBS 2002 第二院選舉逐市鎮結果（70075NED）＋ 2002 年市鎮所屬省（60049GIN）→ 資料/tk-2002.csv（經典大選）。

    python -I _build_2002.py <70075NED TypedDataSet.json> <70075NED RegioS.json> <60049GIN TypedDataSet.json>

單位是市鎮（496 個），比 2023、2025 的市鎮 × 郵遞區粗。排序用郵遞區：市鎮名稱對得上 tk-2023.csv 的取那個市鎮最小的
郵遞區，對不上（之後合併掉的市鎮）取同省的中位數。2002 年工黨（PvdA）與綠色左派（GL）分開參選，各自一欄。
"""
import csv
import json
import os
import re
import sys
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
PARTIES = {"CDA_5": "CDA", "CU_6": "CU", "D66_8": "D66", "GL_9": "GL", "LN_10": "LN", "LPF_11": "LPF",
           "PvdA_13": "PvdA", "SGP_16": "SGP", "SP_17": "SP", "VVD_20": "VVD"}
COLS = ["CDA", "PvdA", "VVD", "LPF", "GL", "SP", "D66", "CU", "SGP", "LN", "其他"]
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())


def main(data_p, regio_p, gin_p):
    names = {r["Key"].strip(): r["Title"].strip() for r in json.load(open(regio_p, encoding="utf-8"))["value"]}
    prov = {}
    for r in json.load(open(gin_p, encoding="utf-8"))["value"]:
        prov["GM" + r["Code_1"].strip()] = {"Friesland": "Fryslân"}.get(r["Naam_38"].strip(), r["Naam_38"].strip())
    post, by_prov = {}, {}
    for r in list(csv.reader(open(os.path.join(HERE, "資料", "tk-2023.csv"), encoding="utf-8")))[2:]:
        if r[3].isdigit():
            k = norm(r[2]); post[k] = min(post.get(k, 9999), int(r[3]))
            by_prov.setdefault(r[0], []).append(int(r[3]))
    out, miss = [], 0
    for r in json.load(open(data_p, encoding="utf-8"))["value"]:
        key = r["RegioS"].strip()
        if not key.startswith("GM"):
            continue
        valid = int(r["GeldigeStemmen_4"] or 0)
        v = {c: 0 for c in COLS}
        for f, p in PARTIES.items():
            v[p] += int(r[f] or 0)
        v["其他"] = valid - sum(v.values())
        name, pv = names.get(key, key), prov.get(key, "")
        pc = post.get(norm(name))
        if pc is None:
            miss += 1
            pc = int(median(by_prov.get(pv, [5000])))
        out.append([pv, int(key[2:]), name, pc, valid] + [v[c] for c in COLS])
    out.sort(key=lambda x: (x[0], x[3], x[1]))
    with open(os.path.join(HERE, "資料", "tk-2002.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["省", "市鎮碼", "市鎮", "郵遞區", "有效票"] + COLS)
        w.writerow(["海外", 0, "（本年不分列）", 0, 0] + [0] * len(COLS))   # load() 略過第一列資料（海外）
        w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8")
    t = sum(x[4] for x in out)
    print("市鎮", len(out), "有效票", t, "郵遞區對不上", miss,
          {c: round(100 * sum(x[5 + i] for x in out) / t, 2) for i, c in enumerate(COLS)})


if __name__ == "__main__":
    main(*sys.argv[1:4])
