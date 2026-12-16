"""聯邦統計局（BFS）國民院選舉逐市鎮 → 資料/ch-YYYY.csv（2023、2019、2015、2007、2003、1999）。

    python -I _build_ch.py <下載資料夾>

來源（BFS PXWeb API，opendata.swiss 登錄；市鎮為 2023 年的現行邊界）：
- px-x-1702020000_105「Parteistimmen und Parteistärke seit 1971: Bezirke und Gemeinden」：各黨得票率（%）→ share-YYYY.json
- px-x-1702020000_101「Wahlberechtigte, Wählende …」：有效選票數（Gültige WZ）→ valid-YYYY.json
- px-x-1702020000_103：各州各黨當選數（現行規則驗證）→ elected.json
- Wikidata：市鎮座標（BFS 市鎮代碼 P771）→ coords.json

代碼 9000 以上是州層級的虛擬單位：「Ausland-CH」（旅外瑞士人）標為區「國外」，只投名單；
其餘（Anderes、Korrespondenzweg 等未分到市鎮的通信票）按同州各市鎮有效票等比分回。
瑞士選民在國民院投「該州席次數」張黨票。BFS 的得票率以「虛擬選民」（黨票 ÷ 州席次）計，
所以每市鎮每黨的第一偏好人數＝得票率 × 有效選票數。
政黨欄：LPS 併入 FDP（2009 年合併）；2021 年合併為中間黨（Mitte）以前，CVP 與 BDP 分開；FGA 併入綠黨；
PdA、團結（Sol.）、POCH 併為「PdA」；SD、FPS、共和黨併為「右翼小黨」；MCR 即日內瓦公民運動（MCG）；其餘進「其他」。
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = ["2023", "2019", "2015", "2007", "2003", "1999"]
MAP = {"FDP": "FDP", "LPS": "FDP", "Mitte": "Mitte", "CVP": "CVP", "BDP": "BDP", "SP": "SP", "SVP": "SVP",
       "GLP": "GLP", "Grüne": "Grüne", "FGA": "Grüne", "EVP": "EVP", "EDU": "EDU", "Lega": "Lega", "MCR": "MCG",
       "PdA": "PdA", "Sol.": "PdA", "POCH": "PdA", "SD": "右翼小黨", "FPS": "右翼小黨", "Rep.": "右翼小黨"}
COLS = ["SVP", "SP", "FDP", "Mitte", "CVP", "BDP", "Grüne", "GLP", "EVP", "EDU", "Lega", "MCG", "PdA", "右翼小黨", "其他"]
# BFS 市鎮代碼區間 → 州（官方編碼依州分段）
RANGES = [(1, 299, "ZH"), (301, 999, "BE"), (1001, 1199, "LU"), (1201, 1299, "UR"), (1301, 1399, "SZ"),
          (1401, 1499, "OW"), (1501, 1599, "NW"), (1601, 1699, "GL"), (1701, 1799, "ZG"), (2001, 2399, "FR"),
          (2401, 2699, "SO"), (2701, 2759, "BS"), (2761, 2899, "BL"), (2901, 2999, "SH"), (3001, 3099, "AR"),
          (3101, 3199, "AI"), (3201, 3499, "SG"), (3501, 3999, "GR"), (4001, 4399, "AG"), (4401, 4999, "TG"),
          (5001, 5399, "TI"), (5401, 5999, "VD"), (6001, 6399, "VS"), (6401, 6599, "NE"), (6601, 6699, "GE"),
          (6701, 6899, "JU")]
REGION = {"VD": "萊芒湖區", "VS": "萊芒湖區", "GE": "萊芒湖區",
          "BE": "中部高原", "FR": "中部高原", "SO": "中部高原", "NE": "中部高原", "JU": "中部高原",
          "BS": "西北", "BL": "西北", "AG": "西北", "ZH": "蘇黎世",
          "GL": "東部", "SH": "東部", "AR": "東部", "AI": "東部", "SG": "東部", "GR": "東部", "TG": "東部",
          "LU": "中部", "UR": "中部", "SZ": "中部", "OW": "中部", "NW": "中部", "ZG": "中部", "TI": "提契諾"}


CANTONS = ["ZH", "BE", "LU", "UR", "SZ", "OW", "NW", "GL", "ZG", "FR", "SO", "BS", "BL", "SH", "AR", "AI", "SG", "GR",
           "AG", "TG", "TI", "VD", "VS", "NE", "GE", "JU"]


def canton(code):
    n = int(code)
    if n >= 9000:   # 州層級的虛擬單位：90NX，NN＝州序號
        return CANTONS[(n - 9000) // 10 - 1]
    return next(c for a, b, c in RANGES if a <= n <= b)


def jsonstat(path):
    d = json.load(open(path, encoding="utf-8"))
    ids = d["id"]
    dims = [d["dimension"][k]["category"] for k in ids]
    keys = [sorted(c["index"], key=c["index"].get) for c in dims]
    labels = [c.get("label", {}) for c in dims]
    sizes = d["size"]
    vals = d["value"]
    out = {}
    for i, v in enumerate(vals):
        idx, r = [], i
        for s in reversed(sizes):
            idx.append(r % s)
            r //= s
        idx.reverse()
        out[tuple(keys[k][j] for k, j in enumerate(idx))] = v
    return ids, keys, labels, out


def main(d):
    sys.stdout.reconfigure(encoding="utf-8")
    co = {}
    for b in json.load(open(os.path.join(d, "coords.json"), encoding="utf-8"))["results"]["bindings"]:
        c = b["code"]["value"].zfill(4)
        lon, lat = b["coord"]["value"].replace("Point(", "").replace(")", "").split()
        co.setdefault(c, (float(lon), float(lat)))
    for y in YEARS:
        ids, keys, labels, share = jsonstat(os.path.join(d, f"share-{y}.json"))
        _, vkeys, _, valid = jsonstat(os.path.join(d, f"valid-{y}.json"))
        names = labels[0]
        plab = labels[2]
        rows, miss, nat = [], [], {c: 0.0 for c in COLS}
        for m in keys[0]:
            v = valid.get((m, y, "6")) or 0
            if not v:
                continue
            row = {c: 0.0 for c in COLS}
            for p in keys[2]:
                s = share.get((m, y, p, "2"))
                if s:
                    row[MAP.get(plab[p], "其他")] += s / 100 * v
            tot = sum(row.values())
            if tot < v * 0.999:
                row["其他"] += v - tot
            cant = canton(m)
            xy = co.get(m)
            if not xy:
                miss.append(m)
                xy = (0.0, 0.0)
            rows.append([cant, REGION[cant], m, names[m].strip(". "), f"{xy[0]:.4f}", f"{xy[1]:.4f}", v]
                        + [round(row[c], 1) for c in COLS])
            for c in COLS:
                nat[c] += row[c]
        # 州層級虛擬單位：旅外 → 區「國外」；其他 → 同州市鎮等比分回
        real = [r for r in rows if int(r[2]) < 9000]
        for r in [r for r in rows if int(r[2]) >= 9000]:
            name = r[3]
            if "Ausland" in name or "étranger" in name or "estero" in name:
                r[1] = "國外"
                real.append(r)
                continue
            same = [x for x in real if x[0] == r[0] and int(x[2]) < 9000]
            tv = sum(x[6] for x in same)
            for x in same:
                f = x[6] / tv
                x[6] += r[6] * f
                for k in range(7, 7 + len(COLS)):
                    x[k] = round(x[k] + r[k] * f, 1)
        rows = real
        for r in rows:
            r[6] = round(r[6])
        # 缺座標的市鎮用同州平均座標（只用來排地理順序）
        for r in rows:
            if r[4] == "0.0000":
                same = [(float(x[4]), float(x[5])) for x in rows if x[0] == r[0] and x[4] != "0.0000"]
                r[4] = f"{sum(a for a, _ in same) / len(same):.4f}"
                r[5] = f"{sum(b for _, b in same) / len(same):.4f}"
        path = os.path.join(HERE, "資料", f"ch-{y}.csv")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["州", "大區", "市鎮碼", "市鎮", "經度", "緯度", "有效票"] + COLS)
            w.writerows(rows)
        t = sum(nat.values())
        print(y, "市鎮", len(rows), "缺座標", len(miss), "有效票", round(t))
        print("   ", {c: round(100 * nat[c] / t, 1) for c in COLS if nat[c]})


if __name__ == "__main__":
    main(sys.argv[1])
