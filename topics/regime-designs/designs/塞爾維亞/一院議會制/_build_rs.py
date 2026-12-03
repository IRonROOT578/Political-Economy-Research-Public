"""RIK 逐投票所名單票 → 資料/rs-YYYY.csv。

    python -I _build_rs.py 2026 <izborni-podaci rounds/680072/results.csv>
    python -I _build_rs.py 2023 <rezultati_2023.csv>

來源：共和國選舉委員會（RIK）逐投票所結果。RIK 網站本機連不上，改用 GitHub 上從 RIK 結果頁抓下的檔：
- 2026：izborni-podaci/izborna-analiza data/rounds/680072/results.csv（8,392 所，11-05 版，含 11-01 的 53 所重新投票；
  早一版 prototipi/Mapa-SRB-izbora 的 10-29 xlsx 不含重新投票，用它重算現行規則會差 1 席）。
- 2023：prototipi/Mapa-SRB-izbora rezultati_2023.csv（8,273 所）。
用現行規則（d'Hondt、3%、族裔 ×1.35）重算，兩屆席次都與官方一致。
區：統計區碼 RS11 貝爾格勒、RS12 伏伊伏丁那、RS21 舒馬迪亞與西塞爾維亞、RS22 南與東塞爾維亞；
RS23（科索沃與梅托希亞區的投票所，實際設在塞爾維亞中部）併入南與東；國外（/33000）與監所（/55001）併入貝爾格勒。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REG = {"RS11": "貝爾格勒", "RS12": "伏伊伏丁那", "RS21": "舒馬迪亞與西部", "RS22": "南與東部", "RS23": "南與東部"}
# 名單號 → 本夾欄；其餘 → 其他
LISTS = {
    "2026": {1: "SNS", 2: "SPS", 3: "學生名單", 4: "SDP", 5: "VMSZ", 6: "SPP", 7: "俄羅斯黨", 8: "本真右派",
             9: "歐洲塞爾維亞", 10: "SDA", 11: "PSS", 17: "阿爾巴尼亞聯盟"},
    "2023": {1: "SNS", 2: "SPS", 3: "SRS", 4: "NO", 5: "NADA", 6: "VMSZ", 7: "SPN", 8: "SPP", 9: "SDA",
             10: "ZBR", 11: "NS", 12: "DJB", 13: "阿爾巴尼亞聯盟", 14: "MI-GLAS", 15: "SNZ", 16: "俄羅斯黨",
             17: "LDP", 18: "ADA"},
}


def rows_of(y, src):
    if src.endswith(".xlsx"):
        from openpyxl import load_workbook
        it = load_workbook(src, read_only=True).worksheets[0].iter_rows(values_only=True)
        h = list(next(it))
        for r in it:
            yield dict(zip(h, r))
    else:
        yield from csv.DictReader(open(src, encoding="utf-8-sig"))


def main(y, src):
    sys.stdout.reconfigure(encoding="utf-8")
    cols = list(dict.fromkeys(LISTS[y].values())) + ["其他"]
    out, tot = [], {c: 0 for c in cols}
    for r in rows_of(y, src):
        code = str(r["sifra_okruga_regiona"])
        reg = REG.get(code[:4], "貝爾格勒")
        v = {c: 0 for c in cols}
        for k, x in r.items():
            if k and k.startswith("lista_") and x not in (None, ""):
                v[LISTS[y].get(int(k[6:]), "其他")] += int(x)
        for c in cols:
            tot[c] += v[c]
        out.append([reg, code, r["sifra_opstine"], r["bm_broj"], int(r["vazeci_glasovi"] or 0)] + [v[c] for c in cols])
    out.sort(key=lambda o: (list(REG.values()).index(o[0]), o[1], int(o[2]), int(o[3])))
    with open(os.path.join(HERE, "資料", f"rs-{y}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["區", "行政區", "市鎮", "投票所", "有效票"] + cols)
        w.writerows(out)
    s = sum(tot.values())
    print(y, len(out), "投票所；名單票", s, {c: round(tot[c] * 100 / s, 2) for c in cols})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
