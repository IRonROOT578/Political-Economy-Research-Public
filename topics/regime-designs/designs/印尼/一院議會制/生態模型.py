"""印尼一院議會制。得票只到官方選區（2024 年 84 區），沒有鄉鎮。

同一個選區分到的單一席次，得票比例相同，所以由同一個孔多賽贏家拿走。
這是資料限度，不是選制的地理預測。見 14。

    python -I 生態模型.py
    python -I 生態模型.py --sweep
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 宗教／多元軸（多元為負、伊斯蘭認同為正）、經濟軸（國家主導為負、市場為正）。見 12。
POS = {
    "印尼團結": (-0.7, -0.15),
    "鬥爭黨": (-0.55, -0.35),
    "民族民主": (-0.25, 0.35),
    "民主黨": (-0.15, 0.4),
    "專業集團": (0.05, 0.3),
    "大印尼": (0.15, 0.05),
    "國民使命": (0.4, 0.2),
    "民族覺醒": (0.45, -0.25),
    "建設統一": (0.55, -0.1),
    "繁榮公正": (0.8, 0.05),
}
POS_BY_YEAR = {}
CORDON = set()
TYPES = [(0.30, 1.0, 0.5), (0.40, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (0.0, 0.0)), (0.5, (0.3, 0.1))]
BALANCED = (0.8, 0.8)
REGION_ORDER = ["蘇門答臘", "加里曼丹", "蘇拉威西", "西爪哇", "中爪哇", "東爪哇", "巴厘努沙", "馬魯古巴布亞"]
THRESHOLD = {2014: 0.035, 2019: 0.04, 2024: 0.04}
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
_UNITS = {}
CUR = [2024]
# 檔案記載的席次，用來對現行規則。2024 的「其他 1」是 Garuda，過不了 4%。
ARCHIVE = {
    2024: {"鬥爭黨": 109, "專業集團": 102, "大印尼": 86, "民族民主": 69, "民族覺醒": 68,
           "繁榮公正": 53, "國民使命": 48, "民主黨": 44, "其他": 1},
    2019: {"鬥爭黨": 128, "專業集團": 85, "大印尼": 78, "民族民主": 59, "民族覺醒": 58,
           "民主黨": 54, "繁榮公正": 50, "國民使命": 44, "建設統一": 19},
    2014: {"鬥爭黨": 109, "專業集團": 91, "大印尼": 73, "民主黨": 61, "國民使命": 48,
           "民族覺醒": 47, "繁榮公正": 40, "建設統一": 38, "民族民主": 35, "其他": 18},
}


def cur_pos():
    p = dict(POS)
    p.update(POS_BY_YEAR.get(CUR[0], {}))
    return p


def prefs():
    return Prefs(cur_pos(), {}, BETA, SPREAD, ALPHA)


def largest_remainder(weights, seats):
    tot = sum(weights.values()) or 1
    q = {k: v * seats / tot for k, v in weights.items()}
    got = {k: int(v) for k, v in q.items()}
    for k in sorted(q, key=lambda k: q[k] - int(q[k]), reverse=True)[:max(0, seats - sum(got.values()))]:
        got[k] += 1
    return got


def sainte_lague(weights, seats):
    got = {k: 0 for k in weights}
    keys = [k for k, w in weights.items() if w > 0]
    if not keys or seats <= 0:
        return got
    for _ in range(seats):
        k = max(keys, key=lambda x: weights[x] / (2 * got[x] + 1))
        got[k] += 1
    return got


def units(year=2024):
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"id-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][4:]
        out = []
        for i, r in enumerate(rows[1:]):
            votes = {c: float(x) for c, x in zip(cols, r[4:]) if float(x)}
            out.append((r[0], r[1], r[2], i, r[2], sum(votes.values()), votes, int(r[3])))
        _UNITS[year] = out
    return _UNITS[year]


def _region_votes(year=2024):
    w = {}
    for u in units(year):
        w[u[0]] = w.get(u[0], 0) + u[5]
    return w


LIST_M = largest_remainder(_region_votes(2024), 232)
LIST_TOTAL = sum(LIST_M.values())
SMD_TOTAL = 348
NEED = 291
REGIONS = [k for k in REGION_ORDER if LIST_M.get(k)]


def voter_groups(parties, types=TYPES):
    return prefs().groups(parties, parties, types, OTHER_POS, (0.8, 0.6))


def pairwise_winner(cands, groups, weight):
    P = {(a, b): 0.0 for a in cands for b in cands if a != b}
    for src, w, order in groups:
        r = [c for c in order if c in cands]
        v = weight(src) * w
        for i, a in enumerate(r):
            for b in r[i + 1:]:
                P[(a, b)] += v
    for a in cands:
        if all(P[(a, b)] > P[(b, a)] for b in cands if b != a):
            return a, False, P
    wins = sorted(((P[(a, b)], a, b) for a in cands for b in cands if a != b and P[(a, b)] > P[(b, a)]), reverse=True)
    locked = set()

    def reach(x, y):
        st, seen = [x], set()
        while st:
            u = st.pop()
            if u == y:
                return True
            for (s, t) in locked:
                if s == u and t not in seen:
                    seen.add(t)
                    st.append(t)
        return False
    for _, a, b in wins:
        if not reach(b, a):
            locked.add((a, b))
    top = [c for c in cands if not any(t == c for _, t in locked)]
    if len(top) > 1:
        first = {c: 0.0 for c in top}
        for src, w, order in groups:
            r = [c for c in order if c in cands]
            if r and r[0] in first:
                first[r[0]] += weight(src) * w
        top.sort(key=lambda c: (-first[c], c))
    return top[0], True, P


def smd_quota(us):
    return largest_remainder({u[3]: u[7] for u in us}, SMD_TOTAL)


def single_seats(us, types=TYPES, shift=False):
    quota = smd_quota(us)
    out, by = {}, {}
    st = {"循環": 0, "非第一偏好第一名當選": 0, "選區內席次同黨": 0}
    for u in us:
        n = quota.get(u[3], 0)
        if not n:
            continue
        d = dict(u[6])
        cands = [p for p in d if p in cur_pos() and d[p] > 0]
        g = voter_groups(cands, types)
        w8 = lambda s, d=d: d.get(s, 0)
        finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                             cur_pos(), withdraw=True)
        w, cyc, _ = pairwise_winner(finals, g, w8)
        out[w] = out.get(w, 0) + n
        by.setdefault(u[0], {})
        by[u[0]][w] = by[u[0]].get(w, 0) + n
        st["循環"] += cyc
        st["非第一偏好第一名當選"] += w != max(cands, key=lambda p: d[p])
        st["選區內席次同黨"] += n
    return out, st, by


def list_seats(us):
    agg = {}
    for u in us:
        d = agg.setdefault(u[0], {})
        for p, v in u[6].items():
            d[p] = d.get(p, 0) + v
    out, by = {}, {}
    for reg, m in LIST_M.items():
        if not m:
            continue
        d = dict(agg.get(reg, {}))
        o = d.pop("其他", 0)
        for i in range(5):
            d[f"其他{i}"] = o / 5
        for p, n in sainte_lague(d, m).items():
            key = "其他" if str(p).startswith("其他") else p
            if n:
                out[key] = out.get(key, 0) + n
                by.setdefault(reg, {})
                by[reg][key] = by[reg].get(key, 0) + n
    return out, by


def head_of_gov(total):
    parties = [p for p, n in total.items() if n and p in cur_pos()]
    pr = prefs()
    groups = [(p, 1.0, pr.rank(pr.pos[p], p, parties, BALANCED)) for p in parties]
    w, cyc, Pw = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    return w, cyc


def coalition(total, pm, need=NEED):
    return prefs().coalition({p: n for p, n in total.items() if p in cur_pos() and (p == pm or p not in CORDON)},
                             pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[6].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values()) or 1
    return {p: v / s for p, v in t.items()}


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def chamber(us, types=TYPES, shift=False):
    smd, st, sby = single_seats(us, types, shift)
    lst, lby = list_seats(us)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, sby, lby


def current_rules(us, year):
    nat = national(us)
    allowed = {p for p, s in nat.items() if s >= THRESHOLD[year] and p != "其他"}
    agg = {}
    for u in us:
        d = agg.setdefault(u[3], [u[7], {}])
        for p, v in u[6].items():
            if p in allowed:
                d[1][p] = d[1].get(p, 0) + v
    out = {}
    for mag, votes in agg.values():
        for p, n in sainte_lague(votes, mag).items():
            if n:
                out[p] = out.get(p, 0) + n
    return out


def report(label, us, year):
    smd, lst, total, st, sby, lby = chamber(us)
    pm, cyc = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{k} {fmt(sby.get(k, {}))}" for k in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("    各區：", "；".join(f"{k}（{LIST_M.get(k, 0)}）{fmt(lby.get(k, {}))}" for k in REGIONS))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    cur = current_rules(us, year)
    print("現行規則重算：", fmt(cur), "合計", sum(cur.values()))
    arch = ARCHIVE[year]
    print("檔案席次：", fmt(arch), "合計", sum(arch.values()))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--projection" in sys.argv:
        return
    if "--sweep" in sys.argv:
        us = units(2024)
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]),
                             ("全部重宗教", [(1.0, 0.4, 1.0)]), ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            pm = head_of_gov(a[2])[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(coalition(a[2], pm)[0])} |")
        return
    for y, label in ((2024, "2024-02 大選"), (2019, "2019-04 大選"), (2014, "2014-04 國會")):
        CUR[0] = y
        print()
        report(label, units(y), y)


if __name__ == "__main__":
    main()
