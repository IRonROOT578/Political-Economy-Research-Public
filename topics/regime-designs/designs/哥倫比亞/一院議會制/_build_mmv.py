"""國家戶政登記處（Registraduría）逐桌（MMV）最終計票 → 資料/sen-YYYY.csv（參議院全國選區、逐投票站、政黨層級）。

    python -I _build_mmv.py <mmvESCRUTINIO….zip> <ArchivosBasicos….zip> <年份>

來源：observatorio.registraduria.gov.co/anexos/MMV_CONGRESO_2026.zip（內含 mmvESCRUTINIOCongreso2026.zip 的 MMV_9999.csv，
以分號分隔：9999;省;市鎮;區;投票站;桌;comuna;職位;選區;黨;候選人;票）。職位 001＝參議院、選區 0＝全國。
同一黨的候選人個人票與只投黨的票（候選人 000）相加＝該黨得票。黨代碼 0 為空白票、0996–0999 為無效、未填等，不計入政黨票（聯盟、運動的代碼從 1000 起，要保留）。
黨名取自基本檔 PARTIDOS（固定長度：代碼 5＋名稱 200），投票站名稱取自 DIVIPOL。
輸出一列一個投票站：省、市鎮、區、投票站、省名、市鎮名、有效黨票、各黨得票（依全國得票排序）。
"""
import collections
import csv
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def basics(path):
    z = zipfile.ZipFile(path)
    party, place = {}, {}
    for n in z.namelist():
        if "PARTIDOS" in n:
            for l in z.read(n).decode("latin-1").splitlines():
                if l.strip():
                    party[int(l[:5])] = l[5:205].strip()
        if "DIVIPOL" in n:
            for l in z.read(n).decode("latin-1").splitlines():
                if l.strip():
                    place[(l[0:2], l[2:5], l[5:7], l[7:9])] = (l[9:21].strip(), l[21:51].strip())
    return party, place


def main(mmv, bas, year, corp=b"001", circ=b"0"):
    sys.stdout.reconfigure(encoding="utf-8")
    party, place = basics(bas)
    votes = collections.defaultdict(collections.Counter)
    nat = collections.Counter()
    z = zipfile.ZipFile(mmv)
    name = [n for n in z.namelist() if n.endswith(".csv")][0]
    n = 0
    with z.open(name) as f:
        for line in io.BufferedReader(f, 1 << 24):
            p = line.split(b";")
            if len(p) < 12 or p[7] != corp or p[8] != circ:
                continue
            code = int(p[9])
            if code == 0 or 996 <= code <= 999:   # 0＝空白票；996–999＝無效、未填等
                continue
            v = int(p[11])
            k = (p[1].decode(), p[2].decode(), p[3].decode()[-2:], p[4].decode())
            votes[k][code] += v
            nat[code] += v
            n += 1
    cols = [c for c, _ in nat.most_common()]
    os.makedirs(os.path.join(HERE, "資料"), exist_ok=True)
    with open(os.path.join(HERE, "資料", f"sen-{year}.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["省", "市鎮", "區", "投票站", "省名", "市鎮名", "有效黨票"] + [party.get(c, str(c)) for c in cols])
        for k in sorted(votes):
            nm = place.get(k, ("", ""))
            w.writerow(list(k) + list(nm) + [sum(votes[k].values())] + [votes[k][c] for c in cols])
    tot = sum(nat.values())
    print(year, "列", n, "投票站", len(votes), "政黨票", tot)
    for c, v in nat.most_common(16):
        print(c, party.get(c), v, round(100 * v / tot, 2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
