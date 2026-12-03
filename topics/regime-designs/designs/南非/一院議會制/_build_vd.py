"""選舉委員會（IEC）全國選舉逐投票區（VD）結果 → 資料/vd-YYYY.csv。

    python -I _build_vd.py <National.zip> <年份>

來源：results.elections.org.za/home/NPEPublicReports/<選舉代號>/…/Downloadable Results/National.zip
（2024 代號 1334，路徑含 National Ballot；2019 代號 699）。檔內是長表：省、市、投票區號、投票所名、
登記人數、廢票、有效票、政黨、得票。2024 用全國（補償）名單票。
輸出一列一個投票區：省、市、投票區、有效票、各黨得票（依全國得票排序）。地理順序：省 → 市 → 投票區號。
"""
import collections
import csv
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main(path, year):
    sys.stdout.reconfigure(encoding="utf-8")
    z = zipfile.ZipFile(path)
    f = io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig", errors="replace")
    rd = csv.reader(f)
    head = next(rd)
    col = {h.strip().replace(" ", "_").split(":")[0]: i for i, h in enumerate(head)}
    pc = col.get("sPartyName", col.get("sPartName"))
    votes = collections.defaultdict(collections.Counter)
    meta, nat = {}, collections.Counter()
    for r in rd:
        if len(r) < len(head):
            continue
        # 投票所名稱可能含未加引號的逗號：前 3 欄（省、市、投票區）從左數，有效票、政黨、得票從右數
        off = len(r) - len(head)
        k = (r[col["Province"]], r[col["Municipality"]], r[col["VD_Number"]])
        party = r[pc + off].strip()
        n = int(r[col["Party_Votes"] + off] or 0)
        votes[k][party] += n
        nat[party] += n
        meta[k] = int(r[col["Total_Valid_Votes"] + off] or 0)
    cols = [p for p, v in nat.most_common() if v > 0]
    os.makedirs(os.path.join(HERE, "資料"), exist_ok=True)
    with open(os.path.join(HERE, "資料", f"vd-{year}.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省", "市", "投票區", "有效票"] + cols)
        for k in sorted(votes):
            w.writerow(list(k) + [sum(votes[k].values())] + [votes[k][c] for c in cols])
    tot = sum(nat.values())
    print(year, "投票區", len(votes), "政黨票", tot, "（各投票區有效票合計", sum(meta.values()), "）")
    for p, v in nat.most_common(14):
        print(p, v, round(100 * v / tot, 2))
    print(sorted({k[0] for k in votes}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
