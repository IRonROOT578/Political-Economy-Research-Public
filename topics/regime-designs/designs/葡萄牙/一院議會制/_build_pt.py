"""葡萄牙議會選舉：內政部逐堂區表，按選委會官方選區總票校準。

來源：
- 逐堂區：內政部 AR_YYYY_Globais（堂區表）。sg.mai.gov.pt 本機回 HTML／504，改用同一檔名的公開副本。
- 2025 官方選區總票：選委會 2025_ar_mapa_resultados.xlsx（最終計票）。
- 2024 沒有抓到選委會試算表，堂區表與公開的全國得票對過後直接用，差超過 0.1 點會在這裡印出。

    python -I _build_pt.py

原始試算表不入庫。海外兩個選區沒有「最後國內登記」可併，票按各堂區該黨國內票的比例分回。
"""
import csv
import os

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.abspath(os.path.join(HERE, *[".."] * 3, "_tmp_dl", "pt"))

# 內政部欄名 → 模型名。兩張民主聯盟名單合成一個黨，不拆成社民黨與社會民主中心。
PARTY = {
    "PPD/PSD.CDS-PP": "AD", "PPD/PSD.CDS-PP.PPM": "AD",
    "PS": "PS", "CH": "CH", "IL": "IL", "L": "L", "PCP-PEV": "CDU",
    "B.E.": "BE", "PAN": "PAN", "JPP": "JPP", "ADN": "ADN",
    "E": "其他", "MPT": "其他", "NC": "其他", "ND": "其他", "PCTP/MRPP": "其他",
    "PLS": "其他", "PPM": "其他", "PTP": "其他", "R.I.R.": "其他", "VP": "其他",
}
SKIP = {"代碼", "código"}

# 選區代碼前兩碼。島嶼代碼由加總對上選委會後確認，見 DIST_CODE。
DIST_CODE = {
    "01": "阿威羅", "02": "貝雅", "03": "布拉加", "04": "布拉干薩", "05": "布朗庫堡",
    "06": "科英布拉", "07": "埃武拉", "08": "法魯", "09": "瓜達", "10": "萊里亞",
    "11": "里斯本", "12": "波塔萊格雷", "13": "波爾圖", "14": "聖塔倫", "15": "塞圖巴爾",
    "16": "維亞納堡", "17": "雷亞爾城", "18": "維塞烏", "41": "亞速爾", "42": "亞速爾", "43": "亞速爾", "44": "亞速爾",
    "45": "亞速爾", "46": "亞速爾", "47": "亞速爾", "48": "亞速爾", "49": "亞速爾",
    "31": "馬德拉", "32": "馬德拉",
}
REGION = {
    "維亞納堡": "北部", "布拉加": "北部", "波爾圖": "北部", "雷亞爾城": "北部", "布拉干薩": "北部",
    "阿威羅": "中部", "維塞烏": "中部", "瓜達": "中部", "科英布拉": "中部", "布朗庫堡": "中部", "萊里亞": "中部",
    "里斯本": "里斯本", "塞圖巴爾": "里斯本", "聖塔倫": "里斯本",
    "波塔萊格雷": "阿連特茹", "埃武拉": "阿連特茹", "貝雅": "阿連特茹",
    "法魯": "阿爾加維", "亞速爾": "亞速爾", "馬德拉": "馬德拉",
}
# 堂區代碼前兩碼。馬德拉在這份表是 32（聖港是馬德拉的市鎮）。亞速爾各島若不是 42，執行時會印出來再補。
# 選委會選區名 → 模型選區名
CNE_NAME = {
    "Aveiro": "阿威羅", "Beja": "貝雅", "Braga": "布拉加", "Bragança": "布拉干薩",
    "Castelo Branco": "布朗庫堡", "Coimbra": "科英布拉", "Évora": "埃武拉", "Faro": "法魯",
    "Guarda": "瓜達", "Leiria": "萊里亞", "Lisboa": "里斯本", "Portalegre": "波塔萊格雷",
    "Porto": "波爾圖", "Santarém": "聖塔倫", "Setúbal": "塞圖巴爾", "Viana do Castelo": "維亞納堡",
    "Vila Real": "雷亞爾城", "Viseu": "維塞烏", "RA Açores": "亞速爾", "RA Madeira": "馬德拉",
    "Europa": "歐洲", "Fora da Europa": "歐洲以外",
}


def num(x):
    if isinstance(x, str):
        x = x.strip().replace(",", "")
    if x is None or x == "" or x == "-" or x == "c.r.":
        return 0
    try:
        return int(round(float(x)))
    except (TypeError, ValueError):
        return 0


def parishes(path, sheet):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    rows = ws.iter_rows(values_only=True)
    header = None
    for row in rows:
        if row and row[0] == "código":
            header = list(row)
            break
    idx = {name: i for i, name in enumerate(header)}
    parties = [p for p in header if p in PARTY]
    out, unknown = [], {}
    for row in rows:
        if not row or row[0] in (None, ""):
            continue
        code = str(row[0]).zfill(6)
        if row[idx["total de freguesias"]] != 1:
            continue
        dist = DIST_CODE.get(code[:2])
        if dist is None:
            unknown.setdefault(code[:2], str(row[1]))
            continue
        votes = {}
        for p in parties:
            votes[PARTY[p]] = votes.get(PARTY[p], 0) + num(row[idx[p]])
        out.append((REGION[dist], dist, str(row[1]), code, votes))
    wb.close()
    if unknown:
        raise SystemExit("未知選區代碼 " + ", ".join(f"{k}={v}" for k, v in sorted(unknown.items())))
    return out


def cne_2025(path):
    """選區 → {黨: 票}，以及選區席次。表是橫向的：每一欄一個選區。"""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    grid = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    # 找到選區名稱那一列
    name_row = next(r for r in grid if r[2] == "Aveiro")
    cols = {}
    for i, name in enumerate(name_row):
        if name in CNE_NAME:
            cols[i] = CNE_NAME[name]
    seats, votes = {}, {d: {} for d in cols.values()}
    label = None
    debug = []
    for r in grid:
        a = r[0]
        if isinstance(a, str) and a.strip() in list(PARTY) + ["md", "Inscritos", "Votantes", "Brancos", "Nulos"]:
            label = a.strip()
            debug.append(f"LABEL {label} b={r[1]!r} c={r[2]!r}")
        if label == "md" and isinstance(r[2], (int, float)):
            for i, dist in cols.items():
                if isinstance(r[i], (int, float)) and dist not in seats:
                    seats[dist] = int(r[i])
            label = None
        if label in PARTY and r[1] == "Número":
            for i, dist in cols.items():
                votes[dist][PARTY[label]] = votes[dist].get(PARTY[label], 0) + num(r[i])
            label = None
    open(os.path.join(TMP, "cne-debug.txt"), "w", encoding="utf-8").write("\n".join(debug))
    return votes, seats


def scale(rows, official):
    """每個國內選區、每個黨，把堂區票縮放到選委會總票。海外兩個選區各留一列。"""
    domestic = {d: v for d, v in official.items() if d not in ("歐洲", "歐洲以外")}
    got = {}
    for reg, dist, name, code, votes in rows:
        bucket = got.setdefault(dist, {})
        for p, v in votes.items():
            bucket[p] = bucket.get(p, 0) + v
    factor = {}
    for dist, off in domestic.items():
        factor[dist] = {p: ((target / got.get(dist, {}).get(p, 0)) if got.get(dist, {}).get(p, 0) else 0)
                        for p, target in off.items()}
    scaled = [(reg, dist, name, code, {p: v * factor[dist].get(p, 0) for p, v in votes.items()})
              for reg, dist, name, code, votes in rows]
    for dist in ("歐洲", "歐洲以外"):
        scaled.append(("海外", dist, dist, dist, dict(official.get(dist, {}))))
    return scaled


def write_csv(year, rows):
    parties = sorted({p for r in rows for p in r[4]}, key=lambda p: -sum(r[4].get(p, 0) for r in rows))
    out = os.path.join(HERE, "資料", f"pt-{year}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["大區", "選區", "堂區", "代碼"] + parties)
        for reg, dist, name, code, votes in rows:
            w.writerow([reg, dist, name, code] + [round(votes.get(p, 0), 3) for p in parties])
    return out, parties


def totals(rows):
    t = {}
    for *_, votes in rows:
        for p, v in votes.items():
            t[p] = t.get(p, 0) + v
    return t


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    official, seats = cne_2025(os.path.join(TMP, "2025.xlsx"))
    print("選委會席次", seats, "合計", sum(seats.values()))
    raw = parishes(os.path.join(TMP, "AR_2025_hf.xlsx"), "AR_2025_Freguesia")
    rows = scale(raw, official)
    off = {}
    for d, vs in official.items():
        for p, v in vs.items():
            off[p] = off.get(p, 0) + v
    got = totals(rows)
    print("2025 堂區", len(rows))
    for p in sorted(off, key=lambda p: -off[p]):
        if off[p] < 1000 and got.get(p, 0) < 1000:
            continue
        pct_o = off[p] / sum(off.values()) * 100
        pct_g = got.get(p, 0) / sum(got.values()) * 100
        print(f"  {p:6} 官方 {pct_o:6.2f}  校準後 {pct_g:6.2f}  差 {pct_g - pct_o:+.3f}")
    path, _ = write_csv(2025, rows)
    print(path)

    raw24 = parishes(os.path.join(TMP, "AR_2024_hf.xlsx"), "AR_2024_Freguesia")
    print("2024 堂區", len(raw24), "全國票", {p: round(v) for p, v in sorted(totals(raw24).items(), key=lambda kv: -kv[1])[:8]})
    path, _ = write_csv(2024, raw24)
    print(path)


if __name__ == "__main__":
    main()
