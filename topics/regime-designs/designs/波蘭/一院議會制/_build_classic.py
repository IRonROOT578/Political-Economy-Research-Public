"""KBW 歷史資料庫 眾議院逐投票所名單票（xls）→ 資料/sejm-YYYY.csv（經典大選，格式同 sejm-2015.csv）。

    python -P -E _build_classic.py 2011 <2011-sejm-gl-lis-obw.xls>
    python -P -E _build_classic.py 2007 <sejm2007-obw-listy.xls>

來源：danewyborcze.kbw.gov.pl（國家選舉辦公室的歷史資料庫）dane/2011/sejmsenat/、dane/2007/sejm/。
- 區：TERYT 前 2 碼＝省；馬佐夫舍省依縣碼分首都（華沙＋周邊 9 縣，同 _build_sejm.py 的 STOL）與其他；1498／1499＝海外，2298／2299／3299＝船上（併入海外）。
- 座標：sejm-2015.csv 同一 TERYT 鄉鎮的平均（只用來排地理順序）；對不到用同縣平均。
"""
import collections
import csv
import os
import sys

import xlrd

HERE = os.path.dirname(os.path.abspath(__file__))
STOL = {"1405", "1408", "1412", "1414", "1417", "1418", "1421", "1432", "1434", "1465"}
REG = {"24": "西里西亞", "30": "大波蘭", "12": "小波蘭", "10": "羅茲", "22": "波美拉尼亞", "02": "下西里西亞－奧波萊",
       "16": "下西里西亞－奧波萊", "06": "盧布林－波德拉謝", "20": "盧布林－波德拉謝", "18": "喀爾巴阡－聖十字",
       "26": "喀爾巴阡－聖十字", "04": "庫亞維－瓦爾米亞", "28": "庫亞維－瓦爾米亞", "32": "西波美拉尼亞－盧布斯卡",
       "08": "西波美拉尼亞－盧布斯卡"}
# 名單欄名（含）→ 本夾欄；其餘→其他
PARTY = {
    "2011": [("Prawo i Sprawiedliw", "PiS"), ("Platforma Obywatels", "PO"), ("Sojusz Lewicy Demok", "SLD"),
             ("Ruch Palikota", "RP"), ("Polskie Stronnictwo", "PSL"), ("Polska Jest Najważn", "PJN"),
             ("Nowa Prawica", "KORWiN"), ("Mniejszoś", "MN")],
    "2007": [("Prawo i Sprawiedliwość", "PiS"), ("Platforma Obywatelska", "PO"), ("Lewica i Demokraci", "LiD"),
             ("Polskie Stronnictwo Ludowe", "PSL"), ("Liga Polskich Rodzin", "LPR"), ("15 - Samoobrona", "SO"),
             ("Mniejszość Niemiecka", "MN")],
}
COLS = {"2011": ["PiS", "PO", "SLD", "RP", "PSL", "PJN", "KORWiN", "MN", "其他"],
        "2007": ["PiS", "PO", "LiD", "PSL", "LPR", "SO", "MN", "其他"]}


def num(x):
    return int(float(x)) if str(x).strip() not in ("", "-") else 0


def main(y, src):
    sys.stdout.reconfigure(encoding="utf-8")
    cols = COLS[y]
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "sejm-2015.csv"), encoding="utf-8")))[1:]
    g6, g4 = collections.defaultdict(list), collections.defaultdict(list)
    for r in ref:
        if r[0] != "海外":
            g6[r[1]].append((float(r[3]), float(r[4])))
            g4[r[1][:4]].append((float(r[3]), float(r[4])))
    avg = lambda v: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v))
    g6 = {k: avg(v) for k, v in g6.items()}
    g4 = {k: avg(v) for k, v in g4.items()}
    sh = xlrd.open_workbook(src).sheet_by_index(0)
    h = [str(c.value).replace("\n", " ") for c in sh.row(0)]
    iT = next(i for i, c in enumerate(h) if c in ("TERYT", "Kod gm."))
    iN = h.index("Nr obw.")
    iV = next(i for i, c in enumerate(h) if c in ("Głosy ważne", "Ważne"))
    pcol = {i: next((p for k, p in PARTY[y] if k in c), "其他") for i, c in enumerate(h) if c[:1].isdigit() and " - " in c}
    out, miss = [], collections.Counter()
    for k in range(1, sh.nrows):
        row = sh.row_values(k)
        t = str(row[iT]).split(".")[0].strip().zfill(6)
        if not t.strip("0"):
            continue
        if t[:4] in ("1498", "1499", "2298", "2299", "3299"):
            reg, xy = "海外", (0.0, 0.0)
        else:
            reg = ("首都" if t[:4] in STOL else "馬佐夫舍") if t[:2] == "14" else REG[t[:2]]
            xy = g6.get(t) or g4.get(t[:4])
            if not xy:
                miss[t] += 1
                xy = (0.0, 0.0)
        v = collections.Counter()
        for i, c in pcol.items():
            v[c] += num(row[i])
        out.append([reg, t, num(row[iN]), f"{xy[0]:.4f}", f"{xy[1]:.4f}", sum(v.values())] + [v.get(c, 0) for c in cols])
    with open(os.path.join(HERE, "資料", f"sejm-{y}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["區", "TERYT", "投票所", "經度", "緯度", "有效票"] + cols)
        w.writerows(out)
    tot = collections.Counter()
    for o in out:
        for c, n in zip(cols, o[6:]):
            tot[c] += n
    s = sum(tot.values())
    print(y, len(out), "投票所；無座標 TERYT", len(miss), list(miss)[:8])
    print({c: round(tot[c] * 100 / s, 2) for c in cols}, "名單票合計", s, "有效票欄", sum(num(sh.cell_value(k, iV)) for k in range(1, sh.nrows)))
    print(collections.Counter(o[0] for o in out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
