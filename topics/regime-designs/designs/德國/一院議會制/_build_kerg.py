"""聯邦選舉主任歷屆「逐選區（Wahlkreis）最終結果」btwYYYY_kerg.csv → 資料/wbz-YYYY.csv（模型格式，一個選區一列）。

    python -I _build_kerg.py <btwYYYY_kerg.csv> <YYYY>

來源：bundeswahlleiterin.de 的 btw_kerg.zip（歷屆合輯）。取每黨「第二票、最終結果」欄；
PDS（1998）、Die Linke.（2005）記 LINKE，F.D.P. 記 FDP，其餘政黨併入「其他」。
單位是選區（1998 年 328 個、2005 年 299 個），比 2013 年後的逐投票區粗，但地理是當年真實的分布。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = ["SPD", "CDU", "GRÜNE", "FDP", "AfD", "CSU", "LINKE", "BSW", "FW", "SSW"]
LANDS = {"1": "Schleswig-Holstein", "2": "Hamburg", "3": "Niedersachsen", "4": "Bremen", "5": "Nordrhein-Westfalen",
         "6": "Hessen", "7": "Rheinland-Pfalz", "8": "Baden-Württemberg", "9": "Bayern", "10": "Saarland", "11": "Berlin",
         "12": "Brandenburg", "13": "Mecklenburg-Vorpommern", "14": "Sachsen", "15": "Sachsen-Anhalt", "16": "Thüringen"}
ALIAS = {"F.D.P.": "FDP", "PDS": "LINKE", "Die Linke.": "LINKE", "DIE LINKE": "LINKE",
         "BÜNDNIS 90/DIE GRÜNEN": "GRÜNE", "GRÜNE": "GRÜNE", "SPD": "SPD", "CDU": "CDU", "CSU": "CSU",
         "FDP": "FDP", "SSW": "SSW", "B90/Gr": "GRÜNE"}
ABBR = {"SH": "1", "HH": "2", "NI": "3", "HB": "4", "NW": "5", "HE": "6", "RP": "7", "BW": "8", "BY": "9", "SL": "10",
        "BE": "11", "BB": "12", "MV": "13", "SN": "14", "ST": "15", "TH": "16"}


def main(src, year):
    raw = open(src, encoding="cp1252").read().replace("\r\n", "\n").split("\n")
    rows = [r.split(";") for r in raw if r and not r.startswith("#")]
    head, kind = rows[0], rows[1]
    has_phase = any(c.strip().startswith("Endg") for c in rows[2])   # 2005 起多一列「最終結果／上屆」
    phase = rows[2] if has_phase else [""] * len(head)
    data = rows[3:] if has_phase else rows[2:]
    cols, name = {}, None
    for i, h in enumerate(head):
        if h.strip():
            name = h.strip()
        ok_phase = (not has_phase) or (i < len(phase) and phase[i].strip().startswith("Endg"))
        if name and i < len(kind) and kind[i].strip() == "Zweitstimmen" and ok_phase:
            cols.setdefault(name, i)
    assert "Gültige" in cols and "SPD" in cols, sorted(cols)[:10]
    clean = lambda x: x.strip().strip('"')
    lands = dict(LANDS)
    for r in data:
        if len(r) > 2 and clean(r[2]) == "99" and clean(r[0]).isdigit() and int(clean(r[0])) > 900:
            lands[str(int(clean(r[0])) - 900)] = clean(r[1])
    out = []
    for r in data:
        if len(r) < 4 or not clean(r[0]).isdigit() or clean(r[2]) in ("", "99") or not (clean(r[2]) in ABBR or clean(r[2]).isdigit()) or int(clean(r[0])) > 900:
            continue
        g = clean(r[2])
        land = ABBR[g] if g in ABBR else str(int(g) - 900 if int(g) > 900 else int(g))
        num = lambda i: int(clean(r[i])) if i < len(r) and clean(r[i]).isdigit() else 0
        valid = num(cols["Gültige"])
        votes = {p: 0 for p in MAIN}
        votes["其他"] = 0
        for p, i in cols.items():
            if p in ("Wahlberechtigte", "Wähler", "Ungültige", "Gültige"):
                continue
            votes[ALIAS.get(p, "其他")] += num(i)
        out.append([land.zfill(2), lands.get(land, land), clean(r[0]).zfill(3), clean(r[0]).zfill(3), clean(r[1]), valid]
                   + [votes[p] for p in MAIN] + [votes["其他"]])
    dst = os.path.join(HERE, "資料", f"wbz-{year}.csv")
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["land_code", "land", "wk_nr", "unit", "name", "valid"] + MAIN + ["其他"])
        w.writerows(out)
    tot = {p: sum(r[6 + i] for r in out) for i, p in enumerate(MAIN + ["其他"])}
    v = sum(r[5] for r in out)
    sys.stdout.reconfigure(encoding="utf-8")
    print(year, "選區", len(out), "有效第二票", v)
    print({p: round(100 * x / v, 2) for p, x in tot.items() if x})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
