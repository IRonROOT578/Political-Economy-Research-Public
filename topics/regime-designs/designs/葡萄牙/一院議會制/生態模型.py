"""葡萄牙一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是假設（見 12）。改假設就重跑，不要手改表。

    python -I 生態模型.py
    python -I 生態模型.py --sweep

得票：內政部逐堂區（2025 按選委會選區總票校準；2024 是內政部全球表，選委會試算表沒抓到）。
海外兩列不進單一選區的切法：按各堂區該黨國內票的比例分回（沒有最後登記區可對）。
現行規則：22 選區封閉名單頓特法，含歐洲、歐洲以外各 2 席。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 經濟軸、文化軸。見 12。
POS = {
    "BE": (-0.85, -0.75),
    "CDU": (-0.9, -0.15),
    "L": (-0.45, -0.8),
    "PS": (-0.35, -0.3),
    "PAN": (-0.2, -0.65),
    "JPP": (0.05, 0.25),
    "AD": (0.35, 0.3),
    "IL": (0.8, -0.4),
    "CH": (0.15, 0.9),
    "ADN": (0.45, 0.85),
}
POS_BY_YEAR = {}
CORDON = {"CH", "ADN"}  # 沒有入過閣。假設，見 12。
TYPES = [(0.30, 1.0, 0.5), (0.40, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.2, 0.0)), (0.5, (0.3, 0.2))]
BALANCED = (0.8, 0.8)
REGION_ORDER = ["北部", "中部", "里斯本", "阿連特茹", "阿爾加維", "亞速爾", "馬德拉"]
CURRENT_SEATS = {
    "阿威羅": 16, "貝雅": 3, "布拉加": 19, "布拉干薩": 3, "布朗庫堡": 4, "科英布拉": 9,
    "埃武拉": 3, "法魯": 9, "瓜達": 3, "萊里亞": 10, "里斯本": 48, "波塔萊格雷": 2,
    "波爾圖": 40, "聖塔倫": 9, "塞圖巴爾": 19, "維亞納堡": 5, "雷亞爾城": 5, "維塞烏": 8,
    "亞速爾": 5, "馬德拉": 6, "歐洲": 2, "歐洲以外": 2,
}
OFFICIAL_2025 = {"AD": 91, "PS": 58, "CH": 60, "IL": 9, "L": 6, "CDU": 3, "BE": 1, "PAN": 1, "JPP": 1}
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
_UNITS = {}
CUR = [2025]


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
    for k in sorted(q, key=lambda k: q[k] - int(q[k]), reverse=True)[:seats - sum(got.values())]:
        got[k] += 1
    return got


def sainte_lague(weights, seats):
    got = {k: 0 for k in weights}
    keys = [k for k, w in weights.items() if w > 0]
    for _ in range(seats):
        k = max(keys, key=lambda x: weights[x] / (2 * got[x] + 1))
        got[k] += 1
    return got


def dhondt(weights, seats):
    got = {k: 0 for k in weights}
    keys = [k for k, w in weights.items() if w > 0]
    for _ in range(seats):
        k = max(keys, key=lambda x: weights[x] / (got[x] + 1))
        got[k] += 1
    return got


def units(year=2025):
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"pt-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][4:]
        out = []
        for i, r in enumerate(rows[1:]):
            votes = {c: float(x) for c, x in zip(cols, r[4:]) if float(x)}
            out.append((r[0], r[1], r[2], i, r[2], sum(votes.values()), votes))
        _UNITS[year] = out
    return _UNITS[year]


def _weights(year=2025):
    w = {}
    for u in units(year):
        if u[0] == "海外":
            continue
        w[u[0]] = w.get(u[0], 0) + u[5]
    return w


_W = _weights()
SMD_N = largest_remainder(_W, 138)
LIST_M = largest_remainder(_W, 92)
for _k, _n in list(LIST_M.items()):
    if 0 < _n < 4:
        SMD_N[_k] = SMD_N.get(_k, 0) + _n
        LIST_M[_k] = 0
SMD_TOTAL = sum(SMD_N.values())
LIST_TOTAL = sum(LIST_M.values())
NEED = (SMD_TOTAL + LIST_TOTAL) // 2 + 1
REGIONS = [k for k in REGION_ORDER if SMD_N.get(k) or LIST_M.get(k)]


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


def cut(rows, n, shift=False):
    target = sum(u[5] for u in rows) / n
    if shift and n > 1:
        acc, k = 0, 0
        while acc < target / 2:
            acc += rows[k][5]
            k += 1
        rows = rows[k:] + rows[:k]
    out, cur, acc = [], [], 0
    for u in rows:
        cur.append(u)
        acc += u[5]
        if acc >= target * (len(out) + 1) - u[5] / 2 and len(out) < n - 1:
            out.append(cur)
            cur = []
    out.append(cur)
    assert len(out) == n and all(out)
    return out


def split_big(rows, n):
    half = sum(u[5] for u in rows) / n / 2
    out = []
    for u in rows:
        k = max(1, int(-(-u[5] // half)))
        out += [u[:5] + (u[5] / k, {p: v / k for p, v in u[6].items()})] * k
    return out


def fold_abroad(us):
    """海外沒有最後登記區。按各堂區該黨國內票的比例分回，不設固定 4 席。"""
    home = [u for u in us if u[0] != "海外"]
    base, extra = {}, {}
    for u in home:
        for p, v in u[6].items():
            base[p] = base.get(p, 0) + v
    for u in us:
        if u[0] != "海外":
            continue
        for p, v in u[6].items():
            extra[p] = extra.get(p, 0) + v
    out = []
    for u in home:
        d = {}
        for p, v in u[6].items():
            d[p] = v + extra.get(p, 0) * (v / base[p] if base.get(p) else 0)
        out.append(u[:5] + (sum(d.values()), d))
    return out


def single_seats(us, types=TYPES, shift=False):
    out, by = {}, {}
    st = {"循環": 0, "非第一偏好第一名當選": 0, "第一偏好過半": 0}
    for k in REGIONS:
        n = SMD_N.get(k, 0)
        if not n:
            continue
        rows = split_big([u for u in us if u[0] == k], n)
        for part in cut(rows, n, shift):
            d = {}
            for u in part:
                for p, v in u[6].items():
                    d[p] = d.get(p, 0) + v
            cands = [p for p in d if p in cur_pos() and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s, d=d: d.get(s, 0)
            finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 cur_pos(), withdraw=True)
            w, cyc, _ = pairwise_winner(finals, g, w8)
            out[w] = out.get(w, 0) + 1
            by.setdefault(k, {})
            by[k][w] = by[k].get(w, 0) + 1
            st["循環"] += cyc
            st["非第一偏好第一名當選"] += w != max(cands, key=lambda p: d[p])
            st["第一偏好過半"] += d[w] > sum(d.values()) / 2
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
    duel = {b: (round(Pw[(w, b)]), round(Pw[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=None):
    need = NEED if need is None else need
    return prefs().coalition({p: n for p, n in total.items() if p in cur_pos() and (p == pm or p not in CORDON)},
                             pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[6].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values()) or 1
    return {p: v / s for p, v in t.items()}


def scale(us, target):
    base = national(us)
    return [u[:6] + ({p: v * target.get(p, 0) / base[p] if base.get(p) else 0 for p, v in u[6].items()},) for u in us]


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def chamber(us, types=TYPES, shift=False):
    folded = fold_abroad(us)
    smd, st, sby = single_seats(folded, types, shift)
    lst, lby = list_seats(folded)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, sby, lby


def current_rules(us):
    agg = {}
    for u in us:
        d = agg.setdefault(u[1], {})
        for p, v in u[6].items():
            if p == "其他":
                continue  # 小黨各自不過門檻；合併成一張名單會多出席次
            d[p] = d.get(p, 0) + v
    out = {}
    for c, m in CURRENT_SEATS.items():
        if not agg.get(c):
            continue  # 2024 表沒有海外兩列
        for p, n in dhondt(agg.get(c, {}), m).items():
            if n:
                out[p] = out.get(p, 0) + n
    return out


def report(label, us):
    smd, lst, total, st, sby, lby = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{k}（{SMD_N.get(k, 0)}）{fmt(sby.get(k, {}))}" for k in REGIONS if SMD_N.get(k)))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("    各區：", "；".join(f"{k}（{LIST_M.get(k, 0)}）{fmt(lby.get(k, {}))}" for k in REGIONS if LIST_M.get(k)))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    cur = current_rules(us)
    print("現行規則重算：", fmt(cur), "合計", sum(cur.values()))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", {k: SMD_N[k] for k in REGIONS})
    print(f"複數 {LIST_TOTAL}：", {k: LIST_M[k] for k in REGIONS if LIST_M.get(k)})
    print("過半", NEED)
    if "--sweep" in sys.argv:
        us = units(2025)
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            pm = head_of_gov(a[2])[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(coalition(a[2], pm)[0])} |")
        return
    for y, label in ((2025, "2025-05 議會選舉"), (2024, "2024-03 議會選舉")):
        CUR[0] = y
        print()
        report(label, units(y))
        if y == 2025:
            got = current_rules(units(y))
            print("與官方席次", {p: (got.get(p, 0), OFFICIAL_2025[p]) for p in OFFICIAL_2025})


if __name__ == "__main__":
    main()
