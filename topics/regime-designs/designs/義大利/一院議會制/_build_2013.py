"""內政部眾議院逐市鎮名單得票（camera_italia-YYYYMMDD.txt）→ 資料/camera-YYYY.csv（經典大選，格式同 camera-2018.csv）。

    python -I _build_2013.py <camera_italia-YYYYMMDD.txt> [2013|2008|2006]（省略＝2013）

來源：DAIT 開放資料 camera-YYYYMMDD.zip（dait.interno.gov.it/documenti/opendata/camera/）。2006–2013 年是附多數獎勵的比例代表制，沒有單一選區；
各市鎮依名稱對到 camera-2018.csv 的大區、選區、單一選區與排序（只用來排地理順序），對不上的放在該選區最後。
瓦萊達奧斯塔（另檔，約 0.1%）與海外選區不計，同 2018、2022 的做法。
名單歸併：自由人民黨→FI；公民選擇（蒙蒂）、中間聯盟、未來與自由、FARE→第三極；左翼生態自由→AVS；
公民革命、勞工共產黨→激左；民主中心等中左盟黨→中左小黨；大南方等中右盟黨→溫和派；
右翼、新力量、龐德之家、三色火焰→極右；南提洛人民黨→SVP；其餘→其他。
2008：自由人民黨→FI；彩虹左翼→AVS；勞工共產黨、批判左翼、共產另類→激左；中間聯盟→第三極；價值義大利→中左小黨；
社會黨→+Europa；南方自治運動→溫和派；右翼－三色火焰、新力量→極右。
2006：橄欖樹→PD；民族聯盟→FdI（其前身）；中間聯盟→第三極；重建共產、義大利共產人→激左；綠黨→AVS；
玫瑰拳頭（激進黨＋社民）→+Europa；價值義大利、歐洲民主聯盟→中左小黨；天民－新社會黨→溫和派；
社會選擇、三色火焰→極右。
"""
import csv
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = {
    "MOVIMENTO 5 STELLE BEPPEGRILLO.IT": "M5S", "PARTITO DEMOCRATICO": "PD", "IL POPOLO DELLA LIBERTA'": "FI",
    "LEGA NORD": "Lega", "FRATELLI D'ITALIA": "FdI", "SINISTRA ECOLOGIA LIBERTA'": "AVS",
    "SCELTA CIVICA CON MONTI PER L'ITALIA": "第三極", "UNIONE DI CENTRO": "第三極", "FUTURO E LIBERTA'": "第三極",
    "FARE PER FERMARE IL DECLINO": "第三極",
    "RIVOLUZIONE CIVILE": "激左", "PARTITO COMUNISTA DEI LAVORATORI": "激左",
    "CENTRO DEMOCRATICO": "中左小黨", "SVP": "SVP",
    "GRANDE SUD - MPA": "溫和派", "MODERATI IN RIVOLUZIONE": "溫和派", "INTESA POPOLARE": "溫和派",
    "LA DESTRA": "極右", "FORZA NUOVA": "極右", "CASAPOUND ITALIA": "極右", "FIAMMA TRICOLORE": "極右",
}
MAPS = {2013: MAP, 2008: {
    "IL POPOLO DELLA LIBERTA'": "FI", "PARTITO DEMOCRATICO": "PD", "LEGA NORD": "Lega", "UNIONE DI CENTRO": "第三極",
    "DI PIETRO ITALIA DEI VALORI": "中左小黨", "LA SINISTRA L'ARCOBALENO": "AVS",
    "PARTITO COMUNISTA DEI LAVORATORI": "激左", "SINISTRA CRITICA": "激左", "PARTITO DI ALTERNATIVA COMUNISTA": "激左",
    "LA DESTRA - FIAMMA TRICOLORE": "極右", "FORZA NUOVA": "極右", "MOVIMENTO PER L'AUTONOMIA ALL.PER IL SUD": "溫和派",
    "PARTITO SOCIALISTA": "+Europa", "SVP": "SVP"}, 2006: {
    "L'ULIVO": "PD", "FORZA ITALIA": "FI", "ALLEANZA NAZIONALE": "FdI", "UNIONE DI CENTRO": "第三極",
    "RIFONDAZIONE COMUNISTA": "激左", "COMUNISTI ITALIANI": "激左", "FEDERAZIONE DEI VERDI": "AVS",
    "LEGA NORD": "Lega", "LA ROSA NEL PUGNO": "+Europa", "DI PIETRO ITALIA DEI VALORI": "中左小黨",
    "U.D.EUR POPOLARI": "中左小黨", "DEM.CRIST.-NUOVO PSI": "溫和派",
    "ALTERNATIVA SOCIALE MUSSOLINI": "極右", "FIAMMA TRICOLORE": "極右", "SVP": "SVP"}}
COLS = ["M5S", "PD", "Lega", "FI", "FdI", "AVS", "+Europa", "第三極", "激左", "溫和派", "極右", "中左小黨", "SVP", "其他"]
norm = lambda s: re.sub(r"[^A-Z]", "", s.upper())


def main(src, year=2013):
    mp = MAPS[year]
    ref = list(csv.reader(open(os.path.join(HERE, "資料", "camera-2018.csv"), encoding="utf-8")))[1:]
    by_name, last = {}, {}
    for r in ref:
        k = norm(r[3])
        if k not in by_name:
            by_name[k] = (r[0], r[1], r[2], int(r[4]))
        last[r[1]] = max(last.get(r[1], 0), int(r[4]))
    circ_region = {}
    for r in ref:
        circ_region.setdefault(r[1], r[0])
    units = defaultdict(lambda: defaultdict(int))
    meta = {}
    miss = 0
    for r in csv.DictReader(open(src, encoding="latin-1"), delimiter=";"):
        circ, com = r["CIRCOSCRIZIONE"].strip(), r["COMUNE"].strip()
        key = (circ, com)
        if key not in meta:
            hit = by_name.get(norm(com))
            if hit and (hit[1] == circ or hit[1].split(" ")[0] == circ.split(" ")[0]):
                meta[key] = hit
            else:
                miss += 1
                regs = sorted({x[0] for x in ref}, key=len, reverse=True)
                reg = circ_region.get(circ) or next((g for g in regs if norm(circ).startswith(norm(g)[:8])), circ)
                meta[key] = (reg, circ, f"（{year} 對不上）", last.get(circ, 0) + 1)
        v = int(r.get("VOTI_LISTA") or r.get("VOTILISTA") or 0)
        units[key][mp.get(r["LISTA"].strip(), "其他")] += v
    out = []
    for key, v in units.items():
        reg, circ, coll, seq = meta[key]
        out.append([reg, circ, coll, key[1], seq, sum(v.values())] + [v.get(c, 0) for c in COLS])
    out.sort(key=lambda x: (x[0], x[4]))
    with open(os.path.join(HERE, "資料", f"camera-{year}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["大區", "選區", "單一選區", "市鎮", "序", "有效票"] + COLS)
        w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8")
    t = sum(x[5] for x in out)
    print("市鎮", len(out), "有效票", t, "對不上", miss,
          {c: round(100 * sum(x[6 + i] for x in out) / t, 2) for i, c in enumerate(COLS)})


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2013)
