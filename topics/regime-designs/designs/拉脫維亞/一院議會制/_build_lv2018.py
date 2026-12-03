"""拉脫維亞 2018 國會（13. Saeima）逐投票所名單票 → 資料/lv-2018.csv。

    python -I _build_lv2018.py <results.json> <locations.json>

- 來源：data.gov.lv 開放資料「13.Saeimas vēlēšanas」（中央選舉委員會 CVK）的 results.json、locations.json；
  投票所（Type 3）1,078 個，其父層是 2021 年行政區改革前的舊市鎮（Type 2，含 Ārzemes 海外），再上一層是 5 個選區。
- 座標：投票所編號在 2018、2022 間大致沿用，依編號對回 資料/lv-2022.csv 的座標；對不到的用同一舊市鎮已對到投票所的平均座標，
  整個舊市鎮都對不到的印出。市鎮欄填 2022 對到的新市鎮名（對不到填舊市鎮名）。
- 政黨依名單號：1 LKS、2 K（新保守黨 JKP）、4 NA、5 PRO、9 SDPS、10 AP、11 LRA（地區聯盟）、13 JV、15 KPV（KPV LV）、16 ZZS；其餘併「其他」。
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTY = {1: "LKS", 2: "K", 4: "NA", 5: "PRO", 9: "SDPS", 10: "AP", 11: "LRA", 13: "JV", 15: "KPV", 16: "ZZS"}
COLS = ["AP", "JV", "K", "KPV", "LKS", "LRA", "NA", "PRO", "SDPS", "ZZS", "其他"]
REGION = {"Rīga": "里加", "Vidzeme": "維澤梅", "Latgale": "拉特加萊", "Kurzeme": "庫爾澤梅", "Zemgale": "澤姆加萊"}


def main(res, loc):
    sys.stdout.reconfigure(encoding="utf-8")
    ref = {}
    for r in list(csv.reader(open(os.path.join(HERE, "資料", "lv-2022.csv"), encoding="utf-8")))[1:]:
        if r[0] != "海外":
            ref[int(r[2])] = (r[1], float(r[3]), float(r[4]))
    locs = {l["Id"]: l for l in json.load(open(loc, encoding="utf-8-sig"))["Locations"]}
    rows, tot = [], {c: 0 for c in COLS}
    for e in json.load(open(res, encoding="utf-8-sig"))["Results"]:
        l = e["Location"]
        if l["Type"] != 3:
            continue
        muni = locs[l["ParentId"]]
        reg = "海外" if muni["Name"] == "Ārzemes" else REGION[locs[muni["ParentId"]]["Name"]]
        v = {c: 0 for c in COLS}
        for c in e["CandidateLists"]:
            v[PARTY.get(c["Number"], "其他")] += c["ValidMarkCount"]["Count"]
        for k, n in v.items():
            tot[k] += n
        rows.append([reg, muni["Name"], l["Number"], ref.get(l["Number"]), v])
    # 對不到編號的：同一舊市鎮已對到者的平均座標
    hit = {}
    for reg, muni, num, g, v in rows:
        if g and reg != "海外":
            hit.setdefault(muni, []).append(g)
    out, miss_st, miss_muni = [], 0, set()
    for reg, muni, num, g, v in rows:
        if reg == "海外":
            name, x, y = "Ārzemes", 0.0, 0.0
        elif g:
            name, x, y = g
        elif muni in hit:
            name, x, y = hit[muni][0][0], sum(h[1] for h in hit[muni]) / len(hit[muni]), sum(h[2] for h in hit[muni]) / len(hit[muni])
            miss_st += 1
        else:
            miss_muni.add(muni)
            continue
        out.append([reg, name, num, f"{x:.4f}", f"{y:.4f}", sum(v.values())] + [v[c] for c in COLS])
    with open(os.path.join(HERE, "資料", "lv-2018.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["區", "市鎮", "投票所", "經度", "緯度", "有效票"] + COLS)
        w.writerows(out)
    s = sum(tot.values())
    print(len(out), "投票所；有效票", s, "；用舊市鎮平均座標", miss_st, "；整個舊市鎮對不到（未輸出）", sorted(miss_muni))
    print({k: (v, round(v * 100 / s, 2)) for k, v in sorted(tot.items(), key=lambda x: -x[1])})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
