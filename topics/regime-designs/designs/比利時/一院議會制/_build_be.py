"""內政部（IBZ）眾議院逐市鎮名單票 → 資料/be-YYYY.csv。

來源：verkiezingsresultaten.belgium.be/xml/YYYY_Chamber.xml（逐市鎮、逐名單票）與
api.electionresults.belgium.be/election-level?Descriptions=Municipality（同順序的 NIS 市鎮代碼）。原始檔不入庫。

    python -I _build_be.py 2024 <YYYY_Chamber.xml> <municipality.json>

- 區（單一選區用）：依 NIS 前綴分弗拉芒、布魯塞爾、瓦隆。
- 名單區：同上；例外是聖熱內絲-羅德地區 6 個便利市鎮投給布魯塞爾名單的票（憲法第 63 條 §4），名單區記布魯塞爾。
  這 6 個市鎮在 XML 裡先列布魯塞爾名單、再列弗拉芒布拉班名單，市鎮的有效票只含前者；本程式依名單號碼重新起算切成兩列。
- 選區：現行 11 個選區，供現行規則重算。
- 驗算：各選區有效票與 XML 選區層一致（2014 布魯塞爾差 357 票，見程式內註記）。
- 外交部特別投票區（Buza）的票各自一列，NIS 記為「選區代碼×1000＋999」；2019 年布魯塞爾的旅外選民（E5）只在選舉區層，補一列記 ×1000＋998。
- 政黨名稱併成模型用的名稱（見 PARTY）；其餘併入「其他」。
"""
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = {"1": "弗拉芒", "23": "弗拉芒", "24": "弗拉芒", "3": "弗拉芒", "4": "弗拉芒", "7": "弗拉芒",
          "21": "布魯塞爾", "25": "瓦隆", "5": "瓦隆", "6": "瓦隆", "8": "瓦隆", "9": "瓦隆"}
CONST = {"1": "安特衛普", "21": "布魯塞爾", "23": "弗拉芒布拉班", "24": "弗拉芒布拉班", "25": "瓦隆布拉班",
         "3": "西弗拉芒", "4": "東弗拉芒", "5": "埃諾", "6": "列日", "7": "林堡", "8": "盧森堡", "9": "那慕爾"}
BUZA = {"Antwerpen": "1", "Brussel-Hoofdstad": "21", "Leuven": "24", "Waals Brabant": "25", "West-Vlaanderen": "3",
        "Oost-Vlaanderen": "4", "Henegouwen": "5", "Luik": "6", "Limburg": "7", "Luxemburg": "8", "Namen": "9"}
E5 = {"Antwerpen": "1", "Brussel": "21", "Leuven": "24", "Nijvel": "25", "Brugge": "3", "Gent": "4", "Bergen": "5",
      "Luik": "6", "Hasselt": "7", "Aarlen": "8", "Namen": "9"}
FACILITY = {23098, 23099, 23100, 23101, 23102, 23103}
# 來源檔的重複列被去掉：2024 林克貝克的布魯塞爾、弗拉芒布拉班 VB 名單恰好都是 36 票，XML 與 API 都只留一筆。
# 補回弗拉芒布拉班那筆後，選區有效票才等於官方 716,685。
FIX = {("2024", 23100): {"VB": 36}}
PARTY = {
    "n-va": "N-VA", "vlaams belang": "VB", "vooruit": "Vooruit", "sp.a": "Vooruit", "cd&v": "CD&V",
    "open vld": "Open Vld", "groen": "Groen", "pvda": "PVDA-PTB", "ptb": "PVDA-PTB", "ptb-pvda": "PVDA-PTB",
    "ptb*pvda": "PVDA-PTB", "mr": "MR", "ps": "PS", "les engagés": "Les Engagés", "cdh": "Les Engagés",
    "ecolo": "Ecolo", "défi": "DéFI", "chez nous": "Chez Nous", "voor u": "Voor U", "voor u / pour vous": "Voor U",
    "blanco": "Blanco", "partij blanco": "Blanco", "parti.j blanco": "Blanco", "team fouad ahidar": "Team Fouad Ahidar",
    "collectif citoyen": "Collectif Citoyen", "parti populaire": "Parti Populaire", "listes destexhe": "Listes Destexhe",
    # 2014 的寫法
    "openvld": "Open Vld", "nva": "N-VA", "pvda+": "PVDA-PTB", "ptb-go !": "PVDA-PTB", "ptb-go!": "PVDA-PTB",
    "ptb*pvda-go !": "PVDA-PTB", "fdf": "DéFI", "f.d.f": "DéFI",
}


def pref(nis):
    s = str(nis)
    return s[:2] if s[0] == "2" else s[0]


def party(name):
    return PARTY.get(name.strip().lower(), "其他")


def main():
    year, xml_path, api_path = sys.argv[1], sys.argv[2], sys.argv[3]
    root = ET.parse(xml_path).getroot()
    levels = root.findall("level")
    muns = [l for l in levels if l.get("description") == "Municipality"]
    api = json.load(open(api_path, encoding="utf-8"))
    assert len(muns) == len(api)
    rows = []
    for m, a in zip(muns, api):
        assert m.find("labels/label").text == a["labels"][0]["label"]
        nis, name = a["nisCode"], next(x["label"] for x in a["labels"] if x["language"] == "Dutch")
        blocks, last = [{}], 0
        for li in m.findall("lists/list"):
            nr = int(li.get("nr"))
            if nr <= last or party(li.get("party")) in blocks[-1] and party(li.get("party")) != "其他":
                blocks.append({})
            last = nr
            p = party(li.get("party"))
            blocks[-1][p] = blocks[-1].get(p, 0) + int(li.get("votes"))
        k = pref(nis)
        if nis in FACILITY:
            assert len(blocks) == 2, (nis, len(blocks))
            rows.append(("弗拉芒", "布魯塞爾", "布魯塞爾", nis, name + "（布魯塞爾名單）", blocks[0]))
            for p, v in FIX.get((year, nis), {}).items():
                blocks[1][p] = blocks[1].get(p, 0) + v
            rows.append(("弗拉芒", "弗拉芒", "弗拉芒布拉班", nis, name, blocks[1]))
        else:
            assert len(blocks) == 1, (nis, name, len(blocks))
            rows.append((REGION[k], REGION[k], CONST[k], nis, name, blocks[0]))
    have_e5 = {pref(r[3]) for r in rows if r[3] % 1000 == 998}
    for c in levels:
        t = [x.text for x in c.findall("labels/label") if x.get("language") == "nl"][0]
        if c.get("description") != "Canton":
            continue
        if t.startswith("Speciaal Kanton: Buza "):
            k, name = BUZA[t.split("Buza ", 1)[1].split(" (")[0]], "外交部特別投票區"   # 2014 寫成「Brussel-Hoofdstad (E3,E4,E5)」
        elif t.endswith(" (E5)") and E5[t[7:-5]] not in have_e5:   # 2019：旅外登記選民只在選舉區層，沒有市鎮列
            k, name = E5[t[7:-5]], "旅外選民"
        else:
            continue
        d = {}
        for li in c.findall("lists/list"):
            p = party(li.get("party"))
            d[p] = d.get(p, 0) + int(li.get("votes"))
        rows.append((REGION[k], REGION[k], CONST[k], int(k) * 1000 + (999 if name == "外交部特別投票區" else 998), name, d))
    rows.sort(key=lambda r: (str(r[3])[:2] if str(r[3])[0] == "2" else str(r[3])[0], r[3], r[1] != "布魯塞爾"))
    parties = sorted({p for r in rows for p in r[5]}, key=lambda p: (p == "其他", -sum(r[5].get(p, 0) for r in rows)))
    out = os.path.join(HERE, "資料", f"be-{year}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["區", "名單區", "選區", "NIS", "市鎮", "有效票"] + parties)
        for r in rows:
            w.writerow(list(r[:5]) + [sum(r[5].values())] + [r[5].get(p, 0) for p in parties])
    # 驗算：各選區有效票與 XML 選區層一致
    got = {}
    for r in rows:
        got[r[2]] = got.get(r[2], 0) + sum(r[5].values())
    for c in levels:
        if c.get("description") == "Constituency":
            t = [x.text for x in c.findall("labels/label") if x.get("language") == "nl"][0].replace("Kieskring ", "")
            k = {"Brussel-Hoofdstad": "21", "Vlaams-Brabant": "23", "Waals-Brabant": "25"}.get(t) or BUZA[t]
            off = got[CONST[k]] - int(c.get("valid-votes"))
            # 2014 布魯塞爾：外交部特別投票區標成「E3,E4,E5」，與市鎮層重疊 357 票（0.07%），來源無法拆開，容許 0.1%
            assert off == 0 or (year == "2014" and abs(off) <= 0.001 * int(c.get("valid-votes"))), (t, got[CONST[k]], c.get("valid-votes"))
            if off:
                print(f"注意：{t} 有效票差 {off:+d}（{off / int(c.get('valid-votes')):+.2%}）")
    sys.stdout.reconfigure(encoding="utf-8")
    print(out, len(rows), "列")


if __name__ == "__main__":
    main()
