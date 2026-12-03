"""BMI 1999、2002 國民議會選舉最終結果（.xls，逐市鎮；維也納逐區）→ 資料/nr-YYYY.csv。

    python -I _build_old.py <xlrd 所在目錄> <NRW1999.xls> 1999
    python -I _build_old.py <xlrd 所在目錄> <NRW02_E_DL.xls> 2002

來源：bmi.gv.at/412/Nationalratswahlen/Nationalratswahl_1999（nrwergebnis1999.zip）、
Nationalratswahl_2002（nrw02_e_dl.zip）。自由論壇 LIF 記 NEOS（同一位置），其餘小黨併入其他。
選舉卡（Wahlkarten）只公布到選區：依同邦各市鎮的有效票比例分回。
1999 有市鎮代碼；2002 只有名稱，依檔內順序（邦 → 選區 → 政治區 → 市鎮）給代碼，保留地理順序。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAND = {"1": "Burgenland", "2": "Kärnten", "3": "Niederösterreich", "4": "Oberösterreich",
        "5": "Salzburg", "6": "Steiermark", "7": "Tirol", "8": "Vorarlberg", "9": "Wien"}
COLS = ["ÖVP", "SPÖ", "FPÖ", "GRÜNE", "NEOS", "BIER", "MFG", "BGE", "LMP", "GAZA", "KPÖ", "KEINE"]
MAP = {"ÖVP": "ÖVP", "SPÖ": "SPÖ", "FPÖ": "FPÖ", "GRÜNE": "GRÜNE", "LIF": "NEOS", "KPÖ": "KPÖ"}
AGG = ("ÖSTERREICH", "OESTERREICH", "LANDESWAHL", "Regionalwahl", "Pol. Bez", "Verw. Bez", "davon", "nicht zu",
       "Mandate", "Wahlkarten")


def num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return 0


def main(lib, src, year):
    sys.path.insert(0, lib)
    import xlrd
    sh = xlrd.open_workbook(src).sheet_by_index(0)
    rows = [sh.row_values(i) for i in range(sh.nrows)]
    hi = next(i for i, r in enumerate(rows) if any(str(c).strip() in ("SPÖ", "ÖVP") for c in r))
    head = [str(c).strip() for c in rows[hi]]
    off = 1 if head[0] == "GKZ" else 0          # 1999 第一欄是代碼
    valid_i = off + 4                             # Wahlberechtigte, Beteiligung, abgegeben, gültig
    party_i = {MAP.get(h, "KEINE"): None for h in head}
    pcols = [(i, MAP.get(h, "其他")) for i, h in enumerate(head) if h and i > valid_i]
    units, wk = [], {}                            # wk：邦 → 選舉卡票
    land, seq, last = None, 0, None
    for r in rows[hi + 3:]:
        name = str(r[off]).strip().replace("\n", " ")
        code = str(r[0]).split(".")[0].strip() if off else ""
        if not name:
            continue
        if off:                                   # 1999：由代碼判斷層級與邦
            if not code or not code[0].isdigit():
                continue
            land = code[0]
            if name == "Wahlkarten" or code.endswith("999"):
                tgt = wk
            elif len(code) == 5 and code.isdigit():
                tgt = None
            else:
                continue
        else:                                     # 2002：由列順序判斷邦
            if name.startswith(("LANDESWAHLK", "LANDESWAHK")):
                land = str(int(land) + 1) if land else "1"
                last = "LWK"
                continue
            if name.startswith("Regionalwahl"):
                last = "RWK"
                continue
            if name.startswith("davon Wahlka"):   # 選舉卡不在市鎮列內；邦、選區各列一次，只取選區那一列
                if last != "RWK":
                    continue
                tgt = wk
            elif name.startswith(AGG) or not re.search(r"[A-Za-zÄÖÜäöü]", name):
                last = "AGG" if name.startswith(AGG) else last
                continue
            else:
                tgt = None
        v = {c: 0 for c in COLS}
        v["其他"] = 0
        for i, p in pcols:
            if i < len(r) and head[i]:
                v[p if p in v else "其他"] += num(r[i])
        if tgt is wk:
            acc = wk.setdefault(land, {k: 0 for k in v})
            for k in v:
                acc[k] += v[k]
            continue
        seq += 1
        gkz = code if off else f"{land}{seq:05d}"
        units.append([f"G{gkz}", LAND[land], name.title(), num(r[off + 1]), num(r[valid_i])] + [v[c] for c in COLS] + [v["其他"]])
    # 選舉卡依同邦有效票比例分回
    for l, acc in wk.items():
        us = [u for u in units if u[1] == LAND[l]]
        tot = sum(u[4] for u in us) or 1
        for u in us:
            share = u[4] / tot
            for j, c in enumerate(COLS + ["其他"]):
                u[5 + j] += round(acc[c] * share)
            u[4] = sum(u[5:])
    dst = os.path.join(HERE, "資料", f"nr-{year}.csv")
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gkz", "land", "name", "eligible", "valid"] + COLS + ["其他"])
        w.writerows(units)
    sys.stdout.reconfigure(encoding="utf-8")
    v = sum(u[4] for u in units)
    tot = {c: sum(u[5 + j] for u in units) for j, c in enumerate(COLS + ["其他"])}
    print(year, "單位", len(units), "有效票", v, {c: round(100 * x / v, 2) for c, x in tot.items() if x})
    print({LAND[l]: sum(1 for u in units if u[1] == LAND[l]) for l in LAND})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
