"""2018 參議院全國選區（datos.gov.co 資料集 75f2-fe2s，逐桌 503 萬列）→ 資料/sen-2018.csv（逐投票站、政黨層級）。

    python -I _build_datos2018.py <放 part_*.csv 的目錄> <ArchivosBasicos….zip（取 DIVIPOL 代碼）>

下載（伺服器端加總，不下載逐桌）：
  https://www.datos.gov.co/resource/75f2-fe2s.csv?$select=ndepto,nmpio,zz,pp,partido,sum(votos) as v
    &$where=ncircunscripcion='NACIONAL' AND partido IS NOT NULL&$group=ndepto,nmpio,zz,pp,partido（每頁 50,000 列）
partido 為空的列是空白票、無效票、未填票，不計入。省、市鎮名稱依 2026 年 DIVIPOL 對回代碼（對不到的市鎮代碼記 999，依名稱排序）。
輸出欄位同 sen-2026.csv：省、市鎮、區、投票站、省名、市鎮名、有效黨票、各黨得票。
"""
import collections
import csv
import glob
import os
import sys
import unicodedata
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(s):
    s = unicodedata.normalize("NFKD", s.upper().replace("Ñ", "N"))
    return "".join(c for c in s if not unicodedata.combining(c)).strip()


def main(folder, bas):
    sys.stdout.reconfigure(encoding="utf-8")
    z = zipfile.ZipFile(bas)
    dept, muni = {}, {}
    for n in z.namelist():
        if "DIVIPOL" in n:
            for l in z.read(n).decode("latin-1").splitlines():
                if l.strip():
                    dept[norm(l[9:21])] = l[0:2]
                    muni[(l[0:2], norm(l[21:51]))] = l[2:5]
    votes = collections.defaultdict(collections.Counter)
    names, nat, miss = {}, collections.Counter(), set()
    for f in sorted(glob.glob(os.path.join(folder, "part_*.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            d = dept.get(norm(r["ndepto"])[:12])
            if d is None:
                miss.add(r["ndepto"])
                continue
            m = muni.get((d, norm(r["nmpio"])), "999")
            k = (d, m, r["zz"].zfill(2), r["pp"].zfill(2), r["nmpio"] if m == "999" else "")
            v = int(float(r["v"]))
            votes[k][r["partido"]] += v
            nat[r["partido"]] += v
            names[k] = (r["ndepto"], r["nmpio"])
    cols = [p for p, v in nat.most_common() if v > 0]
    with open(os.path.join(HERE, "資料", "sen-2018.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省", "市鎮", "區", "投票站", "省名", "市鎮名", "有效黨票"] + cols)
        for k in sorted(votes):
            w.writerow(list(k[:4]) + list(names[k]) + [sum(votes[k].values())] + [votes[k][c] for c in cols])
    tot = sum(nat.values())
    print("投票站", len(votes), "政黨票", tot, "未對到的省", miss)
    print("未對到代碼的市鎮", len({k[4] for k in votes if k[1] == "999"}))
    for p, v in nat.most_common(12):
        print(p, v, round(100 * v / tot, 2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
