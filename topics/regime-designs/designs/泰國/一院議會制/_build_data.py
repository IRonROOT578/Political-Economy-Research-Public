# -*- coding: utf-8 -*-
"""從原始開票資料整理泰國 2026（400 選區）、2023（400 選區）、2019（350 選區）細粒度 CSV。

來源：
- 2026-02：killernay/election-69-OCR-result（官方 กกต. แบบ สส.6/1 PDF OCR，397 區）
          ＋ tihnov/election69（官方 ectreport69 靜態 JSON stats_cons.json 補齊缺漏之 BKK_15、PRI_2、UDN_6）
- 2023-05：thanaphornkanking/thailand-election-2023-data（官方 ectreport66.xlsx result_constituencies_PartyList，400 區）
- 2019-03：electinth/past-election-map（candidate_result_2562.csv，350 區）

執行：
    python _build_data.py <raw_dir>
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "資料")
DEFAULT_RAW = r"C:\Users\Administrator\.gemini\antigravity\brain\89a0b307-2d0f-494a-b843-ecfc5be4e6b4\scratch\th_raw"

# 10 個地理相鄰複數區（共 77 府，依府代碼按相鄰順序排列）
REGIONS = [
    ("曼谷", ["10"]),
    ("曼谷周邊", ["11", "12", "13", "73", "74", "75"]),
    ("中部與西部", ["14", "15", "16", "17", "18", "19", "70", "71", "72", "76", "77"]),
    ("東部", ["20", "21", "22", "23", "24", "25", "26", "27"]),
    ("北部上", ["50", "51", "52", "53", "54", "55", "56", "57", "58"]),
    ("北部下", ["60", "61", "62", "63", "64", "65", "66", "67"]),
    ("東北北", ["42", "39", "41", "43", "38", "47", "48", "49"]),
    ("東北中", ["36", "40", "44", "46", "45", "35", "37"]),
    ("東北南", ["30", "31", "32", "33", "34"]),
    ("南部", ["86", "85", "84", "82", "83", "81", "80", "92", "93", "91", "90", "94", "95", "96"]),
]

PROV_TO_REG = {}
PROV_ORDER = {}
idx = 0
for rname, pids in REGIONS:
    for pid in pids:
        PROV_TO_REG[pid] = rname
        PROV_ORDER[pid] = idx
        idx += 1

assert len(PROV_TO_REG) == 77, f"expected 77 provinces, got {len(PROV_TO_REG)}"

PARTY_2026 = {
    "ประชาชน": "人民黨",
    "ภูมิใจไทย": "自豪泰黨",
    "เพื่อไทย": "為泰黨",
    "ประชาธิปัตย์": "民主黨",
    "เศรษฐกิจ": "經濟黨",
    "รวมไทยสร้างชาติ": "團結建國黨",
    "เพื่อชาติไทย": "為泰國家黨",
    "กล้าธรรม": "敢行黨",
    "รวมใจไทย": "合心泰黨",
    "ประชาชาติ": "民族黨",
    "ใหม่": "新黨",
    "ประชาธิปไตยใหม่": "新民主黨",
    "พลังประชารัฐ": "公民力量黨",
    "ไทยสร้างไทย": "泰建泰黨",
    "เสรีรวมไทย": "自由合泰黨",
    "ไทรวมพลัง": "泰團結力量黨",
}

PARTY_2023 = {
    "ก้าวไกล": "前進黨",
    "เพื่อไทย": "為泰黨",
    "รวมไทยสร้างชาติ": "團結建國黨",
    "ภูมิใจไทย": "自豪泰黨",
    "ประชาธิปัตย์": "民主黨",
    "ประชาชาติ": "民族黨",
    "พลังประชารัฐ": "公民力量黨",
    "เสรีรวมไทย": "自由合泰黨",
    "ไทยสร้างไทย": "泰建泰黨",
    "ประชาธิปไตยใหม่": "新民主黨",
    "ใหม่": "新黨",
    "ชาติพัฒนากล้า": "國家發展勇敢黨",
    "ชาติไทยพัฒนา": "泰國家發展黨",
    "เป็นธรรม": "公正黨",
}

PARTY_2019 = {
    "พลังประชารัฐ": "公民力量黨",
    "เพื่อไทย": "為泰黨",
    "อนาคตใหม่": "未來前進黨",
    "ประชาธิปัตย์": "民主黨",
    "ภูมิใจไทย": "自豪泰黨",
    "เสรีรวมไทย": "自由合泰黨",
    "ชาติไทยพัฒนา": "泰國家發展黨",
    "เศรษฐกิจใหม่": "新經濟黨",
    "ประชาชาติ": "民族黨",
    "เพื่อชาติ": "為國黨",
    "รวมพลังประชาชาติไทย": "合泰之力黨",
    "ชาติพัฒนา": "國家發展黨",
}


def load_prov_ref(raw_dir):
    provs = json.load(open(os.path.join(raw_dir, "tihnov_info_prov.json"), encoding="utf-8"))["province"]
    by_id = {str(p["province_id"]): p for p in provs}
    by_code = {p["prov_id"]: str(p["province_id"]) for p in provs}
    by_th = {p["province"].strip(): str(p["province_id"]) for p in provs}
    return by_id, by_code, by_th


def write_csv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["region", "prov_id", "prov_name", "cons_no", "valid_votes", *cols])
        for r in rows:
            w.writerow(r)


def build_2026(raw_dir, by_id, by_code):
    cols = list(PARTY_2026.values()) + ["其他"]
    agg = {}
    with open(os.path.join(raw_dir, "2026_party_list.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            pid = str(int(row["รหัสจังหวัด"]))
            cno = int(row["เขต"])
            pn = PARTY_2026.get(row["พรรค"].strip(), "其他")
            v = int(float(row["คะแนน"] or 0))
            d = agg.setdefault((pid, cno), {k: 0 for k in cols})
            d[pn] += v

    # Fill missing 3 constituencies from tihnov stats_cons.json
    parties = {str(p["id"]): p["name"].strip() for p in json.load(open(os.path.join(raw_dir, "tihnov_info_party.json"), encoding="utf-8"))}
    stats = json.load(open(os.path.join(raw_dir, "tihnov_stats_cons.json"), encoding="utf-8"))
    for p in stats["result_province"]:
        pid = by_code[p["prov_id"]]
        for c in p["constituencies"]:
            cno = int(c["cons_id"].split("_")[1])
            if cno == 0 or (pid, cno) in agg:
                continue
            d = agg.setdefault((pid, cno), {k: 0 for k in cols})
            for item in c.get("result_party", []):
                pn = PARTY_2026.get(parties.get(str(item["party_id"]), ""), "其他")
                d[pn] += int(item.get("party_list_vote") or 0)

    assert len(agg) == 400, f"expected 400 cons in 2026, got {len(agg)}"
    rows = []
    tot = {k: 0 for k in cols}
    for pid, cno in sorted(agg, key=lambda x: (PROV_ORDER[x[0]], x[1])):
        d = agg[(pid, cno)]
        s = sum(d.values())
        assert s > 0, f"zero votes in {(pid, cno)}"
        for k in cols:
            tot[k] += d[k]
        rows.append([PROV_TO_REG[pid], pid, by_id[pid]["province"], cno, s, *(d[k] for k in cols)])
    write_csv(os.path.join(DATA, "pl-2026.csv"), cols, rows)
    return sum(tot.values()), tot


def build_2023(raw_dir, by_id, by_code):
    import openpyxl
    wb = openpyxl.load_workbook(os.path.join(raw_dir, "2023_ectreport66.xlsx"), read_only=True)
    pmap = {int(r[0]): r[2].strip() for r in list(wb["info_party_overview"].iter_rows(values_only=True))[1:]}
    cols = list(PARTY_2023.values()) + ["其他"]
    agg = {}
    for cid, party_id, votes, _ in list(wb["result_constituencies_PartyList"].iter_rows(values_only=True))[1:]:
        code, cno_s = cid.split("_")
        pid = by_code[code]
        cno = int(cno_s)
        pn = PARTY_2023.get(pmap[int(party_id)], "其他")
        d = agg.setdefault((pid, cno), {k: 0 for k in cols})
        d[pn] += int(votes or 0)

    assert len(agg) == 400, f"expected 400 cons in 2023, got {len(agg)}"
    rows = []
    tot = {k: 0 for k in cols}
    for pid, cno in sorted(agg, key=lambda x: (PROV_ORDER[x[0]], x[1])):
        d = agg[(pid, cno)]
        s = sum(d.values())
        assert s > 0, f"zero votes in {(pid, cno)}"
        for k in cols:
            tot[k] += d[k]
        rows.append([PROV_TO_REG[pid], pid, by_id[pid]["province"], cno, s, *(d[k] for k in cols)])
    write_csv(os.path.join(DATA, "pl-2023.csv"), cols, rows)
    return sum(tot.values()), tot


def build_2019(raw_dir, by_id, by_th):
    cols = list(PARTY_2019.values()) + ["其他"]
    agg = {}
    with open(os.path.join(raw_dir, "2019_candidate_2562.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            pid = by_th[row["province"].strip()]
            cno = int(row["zone"])
            pn = PARTY_2019.get(row["party"].strip(), "其他")
            v = int(float(row["score"] or 0))
            d = agg.setdefault((pid, cno), {k: 0 for k in cols})
            d[pn] += v

    assert len(agg) == 350, f"expected 350 cons in 2019, got {len(agg)}"
    rows = []
    tot = {k: 0 for k in cols}
    for pid, cno in sorted(agg, key=lambda x: (PROV_ORDER[x[0]], x[1])):
        d = agg[(pid, cno)]
        s = sum(d.values())
        assert s > 0, f"zero votes in {(pid, cno)}"
        for k in cols:
            tot[k] += d[k]
        rows.append([PROV_TO_REG[pid], pid, by_id[pid]["province"], cno, s, *(d[k] for k in cols)])
    write_csv(os.path.join(DATA, "cons-2019.csv"), cols, rows)
    return sum(tot.values()), tot


def main():
    raw_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RAW
    os.makedirs(DATA, exist_ok=True)
    by_id, by_code, by_th = load_prov_ref(raw_dir)
    for label, fn in (("2026 pl", build_2026), ("2023 pl", build_2023)):
        s, tot = fn(raw_dir, by_id, by_code)
        print(f"=== {label}: total={s:,} ===")
        for k, v in sorted(tot.items(), key=lambda x: -x[1])[:8]:
            print(f"  {k}: {v:,} ({v/s*100:.2f}%)")
    s19, tot19 = build_2019(raw_dir, by_id, by_th)
    print(f"=== 2019 cons: total={s19:,} ===")
    for k, v in sorted(tot19.items(), key=lambda x: -x[1])[:8]:
        print(f"  {k}: {v:,} ({v/s19*100:.2f}%)")


if __name__ == "__main__":
    main()
