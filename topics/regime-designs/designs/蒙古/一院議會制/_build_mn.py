"""蒙古國家大呼拉爾選舉：維基百科條目的逐選區候選人得票 → 資料/mn-YYYY.csv（政黨層級）。

來源：en.wikipedia.org「2024 Mongolian parliamentary election」的 wikitext（action=raw；Results by constituency 各表
與全國結果表，原出處為選舉總局 GEC 公報）。GEC 網站（gec.gov.mn）抓取時已停用，改用此來源。原始檔不入庫。

    python -I _build_mn.py 2024 <wikitext>

輸出（不含候選人名）：
- 資料/mn-YYYY.csv：區、選區、應選、各黨候選人得票合計、當選數。全額連記下每位選民可投「應選」票。
- 資料/mn-YYYY-比例.csv：全國比例代表名單票與席次。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = {1: "杭愛", 2: "西部", 3: "西部", 4: "杭愛", 5: "中部", 6: "東部", 7: "中部",
          8: "烏蘭巴托", 9: "烏蘭巴托", 10: "烏蘭巴托", 11: "烏蘭巴托", 12: "烏蘭巴托", 13: "烏蘭巴托"}
AREA = {1: "後杭愛、巴彥洪戈爾、前杭愛", 2: "戈壁阿爾泰、扎布汗、烏布蘇、科布多", 3: "巴彥烏列蓋",
        4: "布爾干、鄂爾渾、庫蘇古爾", 5: "達爾汗烏拉、色楞格、中央", 6: "東方、蘇赫巴托、肯特",
        7: "戈壁蘇木貝爾、東戈壁、中戈壁、南戈壁", 8: "巴彥珠爾赫區", 9: "巴彥高勒區", 10: "蘇赫巴托區、欽格爾泰區",
        11: "松吉諾海爾汗區", 12: "汗烏拉區", 13: "巴嘎諾爾、巴嘎杭蓋、納來哈區"}
PARTY = {"Mongolian People's Party": "MPP", "Democratic Party": "DP", "HUN Party": "HUN",
         "National Coalition": "國家聯盟", "Civil Will–Green Party": "公民意志－綠黨",
         "New United Coalition": "新聯合聯盟", "Truth and Right Party": "真理與正義黨"}


def party(raw):
    m = re.search(r"\[\[[^|\]]*\|([^\]]+)\]\]", raw) or re.search(r"\[\[([^\]]+)\]\]", raw)
    name = (m.group(1) if m else raw).strip()
    return PARTY.get(name, "其他")


def main():
    year, path = sys.argv[1], sys.argv[2]
    t = open(path, encoding="utf-8").read()
    rows = []
    for b in re.split(r"\|caption=", t)[1:]:
        m = re.match(r"(\d+)(?:st|nd|rd|th) Constituency", b)
        if not m:
            continue
        n = int(m.group(1))
        votes, won = {}, {}
        for _, cand, p, v in re.findall(r"\|cand(\d+)=(.*?)\|party\1=(.*?)\|votes\1=(\d+)", b.split("}}\n", 1)[0]):
            p = party(p)
            votes[p] = votes.get(p, 0) + int(v)
            if cand.startswith("'''"):
                won[p] = won.get(p, 0) + 1
        rows.append((REGION[n], n, AREA[n], sum(won.values()), votes, won))
    assert len(rows) == 13 and sum(r[3] for r in rows) == 78, (len(rows), sum(r[3] for r in rows))
    i = t.index("|firstround=Proportional")
    nat = t[i:t.index("}}", i)]
    pr = []
    for k, p, v, s, v2, s2 in re.findall(r"\|party(\d+)=(.*?)\|votes\1=(\d*)\|seats\1=(\d*)\|votes\1_2=(\d+)\|seats\1_2=(\d+)", nat):
        pr.append((party(p), int(v or 0), int(s or 0), int(v2), int(s2)))
    parties = sorted({p for r in rows for p in r[4]}, key=lambda p: (p == "其他", -sum(r[4].get(p, 0) for r in rows)))
    os.makedirs(os.path.join(HERE, "資料"), exist_ok=True)
    with open(os.path.join(HERE, "資料", f"mn-{year}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["區", "選區", "範圍", "應選"] + parties + [f"當選:{p}" for p in parties])
        for r in rows:
            w.writerow([r[0], r[1], r[2], r[3]] + [r[4].get(p, 0) for p in parties] + [r[5].get(p, 0) for p in parties])
    agg = {}
    for p, v, s, v2, s2 in pr:
        a = agg.setdefault(p, [0, 0, 0, 0])
        for j, x in enumerate((v, s, v2, s2)):
            a[j] += x
    with open(os.path.join(HERE, "資料", f"mn-{year}-比例.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["黨", "比例票", "比例席", "選區票", "選區席"])
        for p, a in sorted(agg.items(), key=lambda x: -x[1][0]):
            w.writerow([p] + a)
    # 驗算：逐選區當選數與全國表的選區席一致
    for p, a in agg.items():
        got = sum(r[5].get(p, 0) for r in rows)
        assert got == a[3], (p, got, a[3])
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"mn-{year}.csv 13 選區；比例 {sum(a[1] for a in agg.values())} 席；逐選區當選數與全國表一致")


if __name__ == "__main__":
    main()
