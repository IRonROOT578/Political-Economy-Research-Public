"""芬蘭 2011-04 國會選舉 市鎮×黨 → 資料/fi-2011.csv（經典大選）。

    python -I _build_2011.py <e-2011_puo_maa.xml.zip>

來源：正義部 tulospalvelu.vaalit.fi/EKV-2011/e-2011_puo_maa.xml.zip（政黨得票，全國 M／選區 V／市鎮 K／投票區 A 四層；只取 K）。
2011 年有 15 個選區，2015 年起 Kymi＋Etelä-Savo 併為 Kaakkois-Suomi、Pohjois-Savo＋Pohjois-Karjala 併為 Savo-Karjala；
district 欄換成 2015 年起的代碼，模型的分區（DISTRICT_TO_LAND）才對得上。市鎮依 2011 年的編號與名稱（之後合併的市鎮仍各自一列）。
欄位同 fi-2015.csv：id、land（空，模型自己算）、district、name、valid、各黨、其他。
"""
import csv
import io
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARTY = {"SDP": "社民黨", "KOK": "聯合黨", "PS": "芬人黨", "KESK": "中間黨", "VIHR": "綠黨", "VAS": "左翼聯盟",
         "RKP": "瑞典人民黨", "KD": "基民黨"}
COLS = ["社民黨", "聯合黨", "芬人黨", "中間黨", "綠黨", "左翼聯盟", "瑞典人民黨", "基民黨", "現在運動", "其他"]
DIST = {"01": "01", "02": "02", "03": "03", "04": "04", "05": "05", "06": "06", "07": "07", "08": "08", "09": "08",
        "10": "09", "11": "09", "12": "10", "13": "11", "14": "12", "15": "13"}


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    z = zipfile.ZipFile(path)
    root = ET.parse(io.BytesIO(z.read(z.namelist()[0]))).getroot()
    rows, tot = [], {c: 0 for c in COLS}
    for v in root.iter("electoral-area"):
        if v.get("area-type") != "V":
            continue
        d = DIST[v.get("identifier")]
        for k in v.iter("electoral-area"):
            if k.get("area-type") != "K":
                continue
            name = k.find("area-data").get("name")
            n = {c: 0 for c in COLS}
            for nom in k.findall("nominator"):
                n[PARTY.get(nom.get("abbreviation"), "其他")] += int(nom.get("total-votes") or 0)
            for c in COLS:
                tot[c] += n[c]
            rows.append([f"2011-{k.get('identifier')}", "", d, name, sum(n.values())] + [n[c] for c in COLS])
    with open(os.path.join(HERE, "資料", "fi-2011.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "land", "district", "name", "valid"] + COLS)
        w.writerows(rows)
    s = sum(tot.values())
    print(len(rows), "市鎮；有效票", s, {c: (tot[c], round(100 * tot[c] / s, 2)) for c in COLS})


if __name__ == "__main__":
    main(sys.argv[1])
