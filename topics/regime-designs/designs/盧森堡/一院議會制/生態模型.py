"""盧森堡一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12），改假設就重跑，不要手改表。

    python 生態模型.py              # 2023-10 議會選舉重算（含 2018-10）
    python 生態模型.py --sweep      # 敏感度

得票：data.public.lu 逐市鎮名單票（加權票＝票數 ÷ 選區席次），_build_lu.py → 資料/lu-2023.csv（100 市鎮）、lu-2018.csv（102）。
區：現行 4 選區（南、中、北、東）。
單一 36 依現行選區席次（23／21／9／7）分到 4 區（最大餘數），區內依「縣 → 市鎮」順序連續切成票數相近的選區；
超過半個選區的市鎮（盧森堡市、阿爾澤特河畔埃施等）按比例拆成等分（資料只到市鎮）；前 3 名兩兩對決。
複數 24：同 4 區，聖拉古、無法定門檻。
全院 60；過半 31。
偏好：二維（經濟：左 −1 … 右 +1；文化：自由派 −1 … 保守 +1）。每黨選民分三型。
行政首長：全院記名排名投票，孔多賽完成法；須 ≥31。組閣排除從未入閣的右翼民粹政黨（ADR、Liberté），從首長往外依政策距離加到 ≥31。
現行制度對照：4 選區各自最小選舉商數法（Hagenbach-Bischoff，與 d'Hondt 結果相同）、無門檻。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 位置（經濟軸、文化軸），見 12 §2。只在單一屆出現的名單放 POS_BY_YEAR
POS = {
    "CSV": (0.3, 0.4),        # 基督教社會人民黨
    "DP": (0.5, -0.3),        # 民主黨（自由派）
    "LSAP": (-0.4, -0.2),     # 社會主義工人黨
    "ADR": (0.5, 0.9),        # 另類民主改革黨
    "綠黨": (-0.4, -0.7),
    "海盜黨": (0.0, -0.4),
    "左翼": (-0.9, -0.6),
    "Fokus": (0.3, 0.0),
    "Liberté": (0.6, 0.8),
    "KPL": (-1.0, 0.0),       # 共產黨
}
POS_BY_YEAR = {}
# 從未入閣：ADR 自 1987 年成立以來沒有參與過政府；Liberté 2023 年首次參選、同屬右翼民粹。組閣時排除（假設，見 12 §2.3）
CORDON = {"ADR", "Liberté"}
TYPES = [(0.35, 1.0, 0.5), (0.35, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.2, 0.0)), (0.5, (0.3, 0.0))]
BALANCED = (0.8, 0.8)
REGIONS = ["南", "中", "北", "東"]
CURRENT_SEATS = {"南": 23, "中": 21, "北": 9, "東": 7}
SMD_TOTAL, LIST_TOTAL, NEED = 36, 24, 31
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
ACTUAL = {2023: "CSV 21、DP 14、LSAP 11、ADR 5、綠黨 4、海盜黨 3、左翼 2；首長 CSV（CSV＋DP＝35）",
          2018: "CSV 21、DP 12、LSAP 10、綠黨 9、ADR 4、海盜黨 2、左翼 2；首長 DP（DP＋LSAP＋綠黨＝31）"}
_UNITS = {}
CUR = [2023]


def cur_pos():
    p = dict(POS)
    p.update(POS_BY_YEAR.get(CUR[0], {}))
    return p


def prefs():
    return Prefs(cur_pos(), {}, BETA, SPREAD, ALPHA)


def largest_remainder(weights, seats):
    tot = sum(weights.values())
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
    for _ in range(seats):
        k = max(weights, key=lambda x: weights[x] / (got[x] + 1))
        got[k] += 1
    return got


def units(year=2023):
    """[(區, 區, 區, 序, 市鎮, 加權票, {黨: 加權票})]，與比利時夾同一形狀；依 XML 順序（選區 → 縣 → 市鎮）。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"lu-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][4:]
        _UNITS[year] = [(r[0], r[0], r[0], i, r[2], float(r[3]), {c: float(x) for c, x in zip(cols, r[4:]) if float(x)})
                        for i, r in enumerate(rows[1:])]
    return _UNITS[year]


SMD_N = largest_remainder(CURRENT_SEATS, SMD_TOTAL)
LIST_M = largest_remainder(CURRENT_SEATS, LIST_TOTAL)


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
    if len(top) > 1:   # 平手：02 的平手規則——把他排第一的票較多者為先，再依名稱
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
    """資料只到市鎮：超過半個選區大小的市鎮（安特衛普、根特、布魯塞爾市等）按比例拆成等分，各份的政黨比例相同。"""
    half = sum(u[5] for u in rows) / n / 2
    out = []
    for u in rows:
        k = max(1, int(-(-u[5] // half)))
        out += [u[:5] + (u[5] / k, {p: v / k for p, v in u[6].items()})] * k
    return out


def single_seats(us, types=TYPES, shift=False):
    out, by = {}, {}
    st = {"循環": 0, "非第一偏好第一名當選": 0, "第一偏好過半": 0}
    for k in REGIONS:
        for part in cut(split_big([u for u in us if u[0] == k], SMD_N[k]), SMD_N[k], shift):
            d = {}
            for u in part:
                for p, v in u[6].items():
                    d[p] = d.get(p, 0) + v
            cands = [p for p in d if p in cur_pos() and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s: d.get(s, 0)
            # 參選方層：新制誘因下相鄰政黨的共同提名、高票讓低票與退選（shared/tools/參選判定.py）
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
        d = agg.setdefault(u[1], {})
        for p, v in u[6].items():
            d[p] = d.get(p, 0) + v
    out, by = {}, {}
    for reg, m in LIST_M.items():
        d = dict(agg[reg])
        o = d.pop("其他", 0)
        for i in range(5):
            d[f"其他{i}"] = o / 5   # 「其他」視為 5 張小名單
        for p, n in sainte_lague(d, m).items():
            key = "其他" if p.startswith("其他") else p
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


def coalition(total, pm, need=NEED):
    return prefs().coalition({p: n for p, n in total.items() if p in cur_pos() and (p == pm or p not in CORDON)},
                             pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[6].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    return {p: v / s for p, v in t.items()}


def scale(us, target):
    base = national(us)
    return [u[:6] + ({p: v * target.get(p, 0) / base[p] if base.get(p) else 0 for p, v in u[6].items()},) for u in us]


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def chamber(us, types=TYPES, shift=False):
    smd, st, sby = single_seats(us, types, shift)
    lst, lby = list_seats(us)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, sby, lby


def current_rules(us):
    """現行：4 選區各自最小選舉商數法（Hagenbach-Bischoff；與 d'Hondt 同結果），無門檻。"""
    agg = {}
    for u in us:
        d = agg.setdefault(u[0], {})
        for p, v in u[6].items():
            d[p] = d.get(p, 0) + v
    out = {}
    for c, m in CURRENT_SEATS.items():
        for p, n in dhondt({p: v for p, v in agg[c].items() if p != "其他"}, m).items():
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
    print("    各區：", "；".join(f"{k}（{SMD_N[k]}）{fmt(sby.get(k, {}))}" for k in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("    各區：", "；".join(f"{k}（{LIST_M[k]}）{fmt(lby.get(k, {}))}" for k in REGIONS))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    print("現行規則重算：", fmt(current_rules(us)))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        us = units(2023)
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            pm = head_of_gov(a[2])[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(coalition(a[2], pm)[0])} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} | | |")
        nat = national(us)
        for a, b, dd in (("CSV", "LSAP", -3), ("CSV", "LSAP", 3), ("DP", "LSAP", -3)):
            t = dict(nat)
            t[a] += dd / 100
            t[b] -= dd / 100
            r = chamber(scale(us, t))
            pm = head_of_gov(r[2])[0]
            print(f"| {a} {dd:+d}／{b} {-dd:+d} 點 | {fmt(r[0])} | {fmt(r[2])} | 首長 {pm}；{'＋'.join(coalition(r[2], pm)[0])} |")
        return
    for y, label in ((2023, "2023-10 議會選舉"), (2018, "2018-10 議會選舉")):
        CUR[0] = y
        print()
        print("實際：", ACTUAL[y])
        report(label, units(y))


if __name__ == "__main__":
    main()
