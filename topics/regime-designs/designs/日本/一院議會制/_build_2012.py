"""總務省 第 46 回衆議院議員総選挙（2012-12-16）比例代表「市区町村別得票数」47 檔 → 資料/shugiin-2012.csv（經典大選）。

    python -I _build_2012.py <xlrd 所在目錄> <放 pr_01.xls … pr_47.xls 的目錄>

來源：soumu.go.jp/senkyo/senkyo_s/data/shugiin46/shikuchouson_XX.html 的比例代表檔。
政黨歸併：民主党→立憲（同一政治勢力的前身）；日本維新の会→維新；みんなの党、日本未来の党各自一欄（2012 年與維新同時參選，
位置見 生態模型.py OVERRIDE[2012]）；自由民主党、公明党、日本共産党、社会民主党照舊；其餘（新党大地、国民新党、新党改革、幸福実現党等）→其他。
地理：各市區町村依名稱對到 shugiin-2021.csv 的現行小選舉區與排序（只用來排順序）；對不上的放在該縣最後。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = {"自由民主党": "自民", "民主党": "立憲", "公明党": "公明", "日本共産党": "共產", "社会民主党": "社民", "日本維新の会": "維新",
       "みんなの党": "みんな", "日本未来の党": "日本未來"}
COLS = ["自民", "立憲", "維新", "公明", "みんな", "共產", "日本未來", "社民", "其他"]


def main(lib, folder):
    sys.path.insert(0, lib)
    import xlrd
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "shugiin-2021.csv"), encoding="utf-8")))[1:]
    prefs = []
    for r in ref:
        if r[0] not in prefs:
            prefs.append(r[0])
    pos, last = {}, {}
    for r in ref:
        pos.setdefault((r[0], r[3]), (r[1], int(r[2])))
        d = last.get(r[0], ("1", 0))
        last[r[0]] = max(d, (r[1], int(r[2])), key=lambda x: (int(x[0]), x[1]))
    out, miss = [], 0
    for i, pref in enumerate(prefs, 1):
        wb = xlrd.open_workbook(os.path.join(folder, f"pr_{i:02d}.xls"))
        for sh in wb.sheets():
            rows = [sh.row_values(k) for k in range(sh.nrows)]
            hi = next((k for k, r in enumerate(rows) if str(r[0]).startswith("市区町村名")), None)
            if hi is None:
                continue
            head = ["".join(str(c).split()) for c in rows[hi]]   # 欄名去掉所有空白（含全形空白、換行）
            for r in rows[hi + 1:]:
                name = str(r[0]).strip().replace("　", "")
                if not name or name.startswith(("合計", "計", "※")) or name.endswith(("合計", "計")):
                    continue
                v = {c: 0 for c in COLS}
                for j, h in enumerate(head[1:], 1):
                    if not h or h.startswith("得票数"):
                        continue
                    try:
                        n = int(float(r[j] or 0))
                    except ValueError:
                        n = 0
                    v[MAP.get(h, "其他")] += n
                hit = pos.get((pref, name))
                if hit is None:
                    miss += 1
                    d, s = last.get(pref, ("1", 0))
                    hit = (d, s + 1 + miss)
                out.append([pref, hit[0], hit[1], name, sum(v.values())] + [v[c] for c in COLS])
    with open(os.path.join(HERE, "資料", "shugiin-2012.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["都道府縣", "現行小選舉區", "序", "市區町村", "有效票"] + COLS)
        w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8")
    t = sum(x[4] for x in out)
    print("市區町村", len(out), "有效票", t, "對不上", miss, {c: round(100 * sum(x[5 + k] for x in out) / t, 2) for k, c in enumerate(COLS)})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
