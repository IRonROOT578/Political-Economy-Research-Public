"""國家選舉委員會（DVK）國民大會選舉逐投票所結果（JSON）→ 資料/dz-YYYY.csv。

    python -I _build_dz.py <放 rezultati.json 與 volisca_XX_YY.json 的目錄> <年份>

來源：https://volitve.dvk-rs.si/dz2026/data/（rezultati.json：全國各名單；volisca_XX_YY.json：8 個選舉單位 × 11 個選區，
每檔是一個選區內的一般與提前投票所）。名單依 rezultati.json 的代號（st）對到簡稱（knaz）。
郵寄、海外與特殊投票所的票只有選區總數，補成各選區一個「郵寄與其他」單位。
輸出一列一個投票所：選舉單位、選區、投票所、有效票、各名單得票。投票所沒有座標，模型依「選舉單位 → 選區 → 投票所號」排地理順序。
"""
import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(folder, year):
    nat = json.load(open(os.path.join(folder, "rezultati.json"), encoding="utf-8"))
    lists = {x["st"]: x["knaz"] for x in nat["slovenija"]}
    cols = [x["knaz"] for x in sorted(nat["slovenija"], key=lambda x: -x["gl"])]
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "volisca_*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        unit, okraj = d["en_st"], d["st"]
        for v in d["vol"]:
            votes = {c: 0 for c in cols}
            for r in (v.get("rez") or {}).get("rez") or []:
                votes[lists[r["st"]]] += int(r.get("gl") or 0)
            out.append([unit, okraj, v["st"], v["naz"].replace(",", " "), sum(votes.values())] + [votes[c] for c in cols])
    # 郵寄、海外、特殊投票所的票不分到投票所：用 rezultati.json 的逐選區總數減去該選區投票所加總，補成一個「郵寄與其他」單位
    got = {}
    for r in out:
        g = got.setdefault((r[0], r[1]), {c: 0 for c in cols})
        for i, c in enumerate(cols):
            g[c] += r[5 + i]
    for e in nat["enote"]:
        for o in e["okraji"]:
            tot = {c: 0 for c in cols}
            for r in o["rez"]:
                tot[lists[r["st"]]] += int(r.get("gl") or 0)
            g = got.get((e["st"], o["st"]), {c: 0 for c in cols})
            diff = {c: max(0, tot[c] - g[c]) for c in cols}
            if sum(diff.values()):
                out.append([e["st"], o["st"], "9999", "郵寄與其他（選區總數減投票所加總）", sum(diff.values())] + [diff[c] for c in cols])
    out.sort(key=lambda r: (r[0], r[1], int(str(r[2]).lstrip("0") or 0) if str(r[2]).isdigit() else 9999))
    with open(os.path.join(HERE, "資料", f"dz-{year}.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["選舉單位", "選區", "投票所", "名稱", "有效票"] + cols)
        w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8")
    t = sum(r[4] for r in out)
    print(year, "投票所", len(out), "有效票", t, "（官方有效票", nat["velj"], "）")
    print({c: round(100 * sum(r[5 + i] for r in out) / t, 2) for i, c in enumerate(cols)})
    print({x["knaz"]: round(100 * x["gl"] / nat["velj"], 2) for x in nat["slovenija"]})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
