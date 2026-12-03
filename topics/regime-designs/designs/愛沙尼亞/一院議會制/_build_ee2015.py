"""愛沙尼亞 2015 國會逐投票所名單票 → 資料/rk-2015.csv（經典大選）。

    python -I _build_ee2015.py <頁面目錄> <ehak_all.csv>

- 來源：國家選舉委員會 rk2015.vvk.ee 的「Detailne hääletamistulemus」網頁表格
  （detailed-<選區>.html → detailed/<縣>/<縣>.html → detailed/<縣>/<市鎮>.html；開放資料平台沒有 2015）。
  頁面目錄裡的檔名是路徑把「/」換成「_」。
- 市鎮頁每個投票所兩欄：J<n>（紙本）與 J<n>E（歸到該投票所的網路票；各 J<n>E 加總＝E*），投票所的票＝兩欄相加，**不需推估**。
  每黨用「Nimekiri kokku」（名單合計）列。
- 2015 年是 2017 年行政區改革前的舊市鎮（213 個，含塔林 8 區）。座標：Wikidata 依 EHAK 碼（P1140）＋愛沙尼亞文名稱對；
  同碼多筆時取名稱相符者；Wikidata 沒有的 32 個（多為城鎮）用 BYNAME 的鎮中心約略座標。對不到的印出。
- 海外（Välisriigid）只有選區層級數字，沒有市鎮頁，不含（約 0.3% 的票）。
"""
import csv
import glob
import html
import os
import re
import sys

PARTY = {"Eesti Reformierakond": "RE", "Eesti Keskerakond": "KESK", "Eesti Konservatiivne Rahvaerakond": "EKRE",
         "Erakond Isamaa ja Res Publica Liit": "IRL", "Sotsiaaldemokraatlik Erakond": "SDE", "Eesti Vabaerakond": "EVA",
         "Erakond Eestimaa Rohelised": "EER", "Eestimaa Ühendatud Vasakpartei": "EÜVP"}
DIST = {1: "塔林一", 2: "塔林二", 3: "塔林三", 4: "哈留－拉普拉", 5: "三島", 6: "西維魯", 7: "東維魯",
        8: "耶爾瓦－維爾揚迪", 9: "約蓋瓦－塔爾圖縣", 10: "塔爾圖市", 11: "東南", 12: "派爾努"}
# Wikidata 沒有 EHAK 碼的舊市鎮（多為城鎮）：鎮中心約略座標，只用來排地理順序
BYNAME = {"Aegviidu vald": (25.61, 59.29), "Kiili vald": (24.84, 59.31), "Nissi vald": (24.30, 59.11), "Paldiski linn": (24.05, 59.36),
          "Saku vald": (24.66, 59.30), "Saue linn": (24.55, 59.32), "Haapsalu linn": (23.54, 58.94), "Lääne-Nigula vald": (23.73, 58.95),
          "Kuressaare linn": (22.48, 58.25), "Kunda linn": (26.53, 59.50), "Vinni vald": (26.43, 59.30), "Väike-Maarja vald": (26.25, 59.13),
          "Kiviõli linn": (26.97, 59.36), "Kohtla-Järve linn": (27.27, 59.40), "Kohtla-Nõmme vald": (27.21, 59.36),
          "Narva-Jõesuu linn": (28.04, 59.46), "Sillamäe linn": (27.76, 59.40), "Paide linn": (25.56, 58.89), "Mõisaküla linn": (25.19, 58.10),
          "Viljandi vald": (25.55, 58.36), "Võhma linn": (25.55, 58.63), "Jõgeva linn": (26.39, 58.75), "Mustvee linn": (26.94, 58.85),
          "Põltsamaa linn": (25.97, 58.65), "Elva linn": (26.42, 58.22), "Tartu linn": (26.72, 58.38), "Tõrva linn": (25.93, 58.00),
          "Valga linn": (26.05, 57.78), "Pärnu linn": (24.50, 58.39), "Sindi linn": (24.67, 58.40), "Tootsi vald": (24.83, 58.57),
          "Vändra vald (alev)": (25.03, 58.65)}
COLS = ["EER", "EKRE", "EVA", "EÜVP", "IRL", "KESK", "RE", "SDE", "其他"]


def cells(row):
    return [re.sub(r"<[^>]+>|\s+", " ", x).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]


def main(pdir, geo_csv):
    sys.stdout.reconfigure(encoding="utf-8")
    geo = {}
    for r in csv.DictReader(open(geo_csv, encoding="utf-8")):
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r["coord"])
        if m:
            geo.setdefault(r["e"].zfill(4), []).append((r["l"], float(m.group(1)), float(m.group(2))))
    read = lambda f: html.unescape(open(os.path.join(pdir, f), encoding="utf-8").read())
    link = lambda t, folder=None: [m.replace("/", "_") for m in re.findall(r'href="(?:\.\./\.\./)?(detailed/\d{4}/\d{4}\.html)"', t)] + \
        ([f"detailed_{folder}_{m}" for m in re.findall(r'href="(\d{4}\.html)"', t)] if folder else [])
    dist_of = {}
    for d in range(1, 13):                                # 選區頁只展開本選區的縣（或塔林各區、塔爾圖市）連結
        for f in link(read(f"detailed-{d}.html")):
            if os.path.exists(os.path.join(pdir, f)):
                dist_of.setdefault(f, d)
    for f, d in list(dist_of.items()):                    # 縣頁（檔名縣碼＝市鎮碼）用相對連結列出該縣各市鎮
        _, c1, c2 = f[:-5].split("_")
        if c1 == c2:
            for g in link(read(f), c1):
                if g.split("_")[1] == c1 and os.path.exists(os.path.join(pdir, g)):
                    dist_of.setdefault(g, d)
    rows, tot, miss = [], {c: 0 for c in COLS}, []
    for f, d in sorted(dist_of.items(), key=lambda x: (x[1], x[0])):
        t = read(f)
        trs = [cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)]
        hdr = next((r for r in trs if r and r[0] == "Reg nr"), None)
        if hdr is None or not any(re.fullmatch(r"J\d+", h) for h in hdr):
            continue                                      # 縣頁（欄是市鎮），不是市鎮頁
        name = re.findall(r"Andmed seisuga", t) and re.sub(r"<[^>]+>", "", re.findall(r"<h\d[^>]*>(.*?)</h\d>", t, re.S)[-1]).strip()
        st = [h for h in hdr if re.fullmatch(r"J\d+", h)]
        idx = {h: i for i, h in enumerate(hdr)}          # 2015 的「Nimekiri kokku」列第一欄是空格，欄位與表頭對齊
        v = {s: {c: 0 for c in COLS} for s in st}
        cur = None
        for r in trs:
            if len(r) == 1 and r[0]:
                cur = PARTY.get(r[0], "其他")
            elif len(r) > 1 and r[1] == "Nimekiri kokku" and cur:
                for s in st:
                    p = r[idx[s]] if idx[s] < len(r) else ""
                    e = r[idx[s + "E"]] if s + "E" in idx and idx[s + "E"] < len(r) else ""
                    v[s][cur] += int(p or 0) + int(e or 0)
                cur = None
        code = f.split("_")[2][:4]
        cand = geo.get(code, [])
        hit = [g for g in cand if g[0] and name and (g[0] == name or name.startswith(g[0]) or g[0].startswith(name.split()[0]))]
        g = (hit or cand or [None])[0]
        if g is None and name in BYNAME:
            g = (name, *BYNAME[name])
        if g is None:
            miss.append(f"{code} {name}")
            continue
        for s in st:
            for k, n in v[s].items():
                tot[k] += n
            rows.append([DIST[d], name, int(s[1:]), f"{g[1]:.4f}", f"{g[2]:.4f}", sum(v[s].values())] + [v[s][c] for c in COLS])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "資料", "rk-2015.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["區", "市鎮", "投票所", "經度", "緯度", "有效票"] + COLS)
        w.writerows(rows)
    s = sum(tot.values())
    print(len(rows), "投票所；市鎮", len({(r[0], r[1]) for r in rows}), "；有效票", s)
    print({k: (n, round(n * 100 / s, 2)) for k, n in sorted(tot.items(), key=lambda x: -x[1])})
    print("對不到座標：", miss)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
