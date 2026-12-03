"""盧森堡議會選舉逐市鎮名單票 → 資料/lu-YYYY.csv。

來源：data.public.lu「Elections législatives YYYY (données officieuses)」XML（elections.etat.lu v2.1 格式：
國 → 選區（REGION）→ 縣（CANTON）→ 市鎮（COMMUNE））。原始檔不入庫。

    python -I _build_lu.py 2023 <leg-YYYY.xml>

- 每位選民的票數等於選區席次（名單票算滿額、或分給各名單候選人）；本檔寫的是**加權票**＝各名單票數 ÷ 選區席次，
  與官方 pourcentagePondere 同一算法。
- 列順序依 XML（選區 → 縣 → 市鎮），單一選區依此順序連續切。
- 名單以縮寫（sigle）併成模型名稱（見 PARTY）；其餘併入「其他」。
- 驗算：各選區加權票合計等於選區層的 suffragesTotal ÷ 席次。
"""
import csv
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = {"Centre": "中", "Sud": "南", "Nord": "北", "Est": "東"}
PARTY = {"CSV": "CSV", "DP": "DP", "LSAP": "LSAP", "ADR": "ADR", "déi gréng": "綠黨", "PIRATEN": "海盜黨",
         "déi Lénk": "左翼", "FOKUS.": "Fokus", "LIBERTÉ-FRÄIHEET !": "Liberté", "KPL": "KPL"}


def party(sigle):
    return PARTY.get((sigle or "").strip(), "其他")


def lists(e):
    d = {}
    for l in e.findall("resultats/listes/liste"):
        p = party(l.findtext("sigles/sigle"))
        d[p] = d.get(p, 0) + int(l.get("suffragesTotal"))
    return d


def main():
    year, path = sys.argv[1], sys.argv[2]
    root = ET.parse(path).getroot()
    rows, check = [], {}
    for reg in root.iter("entite"):
        if reg.get("type") != "REGION":
            continue
        name, m = REGION[reg.findtext("nom")], int(reg.get("mandats"))
        check[name] = (sum(lists(reg).values()) / m, 0.0)
        for can in reg.findall("entites/entite"):
            for com in can.findall("entites/entite"):
                assert com.get("type") == "COMMUNE"
                d = {p: v / m for p, v in lists(com).items()}
                rows.append((name, can.findtext("nom"), com.findtext("nom"), d))
                check[name] = (check[name][0], check[name][1] + sum(d.values()))
    for k, (a, b) in check.items():
        assert abs(a - b) < 0.01, (k, a, b)
    parties = sorted({p for r in rows for p in r[3]}, key=lambda p: (p == "其他", -sum(r[3].get(p, 0) for r in rows)))
    out = os.path.join(HERE, "資料", f"lu-{year}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["區", "縣", "市鎮", "加權票"] + parties)
        for r in rows:
            w.writerow(list(r[:3]) + [round(sum(r[3].values()), 3)] + [round(r[3].get(p, 0), 3) for p in parties])
    sys.stdout.reconfigure(encoding="utf-8")
    print(out, len(rows), "市鎮；各選區加權票與選區層一致")


if __name__ == "__main__":
    main()
