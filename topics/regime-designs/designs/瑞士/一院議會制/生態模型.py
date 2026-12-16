"""瑞士一院議會制：得票 → 選制 → 席次 → 首長、組閣。

國會 200＝單一 120（top-3 孔多賽）＋複數 80（7 大區、聖拉古、無門檻）。首長全院記名排名、孔多賽、≥101；
30 日預設值；建設性更新（挑戰者一對一 ≥101）。

    python 生態模型.py            # 2023、2019、2015 與經典 2007、2003、1999
    python 生態模型.py --projection  # 推估第 3 屆（暫以 2023 得票）
    python 生態模型.py --poll     # 民調 Sotomo 2026-09（2023 市鎮地理縮放）
    python 生態模型.py --sweep    # 敏感度
    python 生態模型.py --current  # 現行規則（26 州 Hagenbach-Bischoff，不含名單聯合）重算

得票：BFS 逐市鎮政黨得票率 × 有效選票（資料/ch-YYYY.csv，_build_ch.py）；旅外瑞士人只投名單，按各區國內票等比分配。
單一 120、複數 80：依人口（2023 各州國民院席次加總）分到 7 大區（最大餘數）；區內依「州（地理序）→ 州內市鎮座標 Hilbert 序」連續切，原則上不跨州，
大市鎮（有效票超過半席）先等分。複數 80：同 7 區。
偏好：二維（經濟：左 −1 … 右 +1；開放 −1 … 保守、主權、限移民 +1）。每黨選民分三型＋均衡型。
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 參選判定 import finals_for as _finals_for  # noqa: E402

POS = {
    "SVP": (0.6, 0.9), "FDP": (0.7, 0.1), "Mitte": (0.1, 0.2), "CVP": (0.1, 0.3), "BDP": (0.3, 0.2),
    "GLP": (0.3, -0.6), "SP": (-0.7, -0.6), "Grüne": (-0.6, -0.8), "EVP": (0.0, 0.3), "EDU": (0.4, 0.9),
    "Lega": (0.3, 0.8), "MCG": (0.0, 0.7), "PdA": (-1.0, -0.6), "右翼小黨": (0.3, 1.0),
}
LOCAL = {"Lega": ("TI",), "MCG": ("GE",)}      # 地區性政黨只在自己的州參選
TYPES = [(0.3, 1.0, 0.5), (0.3, 0.5, 1.0), (0.4, 0.8, 0.8)]
BALANCED = (0.8, 0.8)
REGIONS = ["萊芒湖區", "中部高原", "西北", "蘇黎世", "東部", "中部", "提契諾"]
CANTON_ORDER = ["GE", "VD", "VS", "NE", "JU", "FR", "BE", "SO", "BS", "BL", "AG", "ZH", "SH", "TG", "SG", "AR", "AI",
                "GL", "GR", "ZG", "LU", "NW", "OW", "UR", "SZ", "TI"]
ABROAD = "國外"
SMD_TOTAL, LIST_TOTAL, NEED = 120, 80, 101
YEARS = ["2023", "2019", "2015", "2007", "2003", "1999"]
# 現行國民院 200 席實際結果，併黨方式同 _build_ch.py：LPS→FDP、FGA→綠黨、PdA＋團結→PdA、SD／FPS→右翼小黨；
# 其他＝基督教社會黨（CSP）、LdU。出處見 14 §6（2015–2023 BFS；1999–2007 依維基百科各屆頁的逐黨席次）。
ACTUAL = {
    "2023": {"SVP": 62, "SP": 41, "Mitte": 29, "FDP": 28, "Grüne": 23, "GLP": 10, "EVP": 2, "EDU": 2, "MCG": 2, "Lega": 1},
    "2019": {"SVP": 53, "SP": 39, "FDP": 29, "Grüne": 28, "CVP": 25, "GLP": 16, "BDP": 3, "EVP": 3, "Lega": 1,
             "EDU": 1, "PdA": 2},
    "2015": {"SVP": 65, "SP": 43, "FDP": 33, "CVP": 27, "Grüne": 11, "GLP": 7, "BDP": 7, "EVP": 2, "Lega": 2, "MCG": 1,
             "PdA": 1, "其他": 1},
    "2007": {"SVP": 62, "SP": 43, "FDP": 35, "CVP": 31, "Grüne": 20, "GLP": 3, "EVP": 2, "EDU": 1, "Lega": 1, "PdA": 1,
             "其他": 1},
    "2003": {"SVP": 55, "SP": 52, "FDP": 40, "CVP": 28, "Grüne": 14, "EVP": 3, "PdA": 3, "EDU": 2, "Lega": 1,
             "右翼小黨": 1, "其他": 1},
    "1999": {"SP": 51, "FDP": 49, "SVP": 44, "CVP": 35, "Grüne": 9, "EVP": 3, "PdA": 3, "Lega": 2, "EDU": 1,
             "右翼小黨": 1, "其他": 2},
}
assert all(sum(v.values()) == 200 for v in ACTUAL.values())
# 經典大選的當屆位置（只改有明顯差異的）
POS_BY_YEAR = {"1999": {"SVP": (0.6, 0.7), "FDP": (0.6, 0.2)}, "2003": {"SVP": (0.6, 0.8)}}
CUR = ["2023"]


def pos(p):
    return POS_BY_YEAR.get(CUR[0], {}).get(p, POS[p])


def hilbert(x, y, n=1 << 10):
    d, s = 0, n >> 1
    while s:
        rx, ry = int(x & s > 0), int(y & s > 0)
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        s >>= 1
    return d


_U = {}


def load(y):
    """[(州, 市鎮碼, 經度, 緯度, 有效票, {黨: 票}, 大區)]"""
    if y not in _U:
        with open(os.path.join(HERE, "資料", f"ch-{y}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][7:]
        _U[y] = [(r[0], r[2], float(r[4]), float(r[5]), float(r[6]),
                  {c: float(v) for c, v in zip(cols, r[7:]) if float(v) > 0}, r[1]) for r in rows[1:]]
    return _U[y]


def largest_remainder(weights, seats):
    tot = sum(weights.values())
    q = {k: v * seats / tot for k, v in weights.items()}
    got = {k: int(v) for k, v in q.items()}
    for k in sorted(q, key=lambda k: q[k] - got[k], reverse=True)[:seats - sum(got.values())]:
        got[k] += 1
    return got


def sainte_lague(weights, seats):
    got = {k: 0 for k in weights}
    keys = [k for k, w in weights.items() if w > 0]
    for _ in range(seats):
        k = max(keys, key=lambda x: weights[x] / (2 * got[x] + 1))
        got[k] += 1
    return got


def rank_from(me, cands, w):
    a = pos(me)
    return sorted(cands, key=lambda c: (sum((wi * (x - y)) ** 2 for wi, x, y in zip(w, pos(c), a)), c))


def voter_groups(parties, types=TYPES):
    g = [(p, t[0], rank_from(p, parties, t[1:])) for p in parties for t in types]
    for w, xy in ((0.5, (0.0, -0.2)), (0.5, (0.2, 0.3))):     # 「其他」的選民
        g.append(("其他", w, sorted(parties, key=lambda c: (sum((0.8 * (a - b)) ** 2 for a, b in zip(pos(c), xy)), c))))
    return g


def pairwise_winner(cands, groups, weight):
    cands = sorted(cands)
    P = {(a, b): 0.0 for a in cands for b in cands if a != b}
    for src, w, order in groups:
        v = weight(src) * w
        if not v:
            continue
        r = [c for c in order if c in cands]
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
            for s, t in locked:
                if s == u and t not in seen:
                    seen.add(t)
                    st.append(t)
        return False
    for _, a, b in wins:
        if not reach(b, a):
            locked.add((a, b))
    top = [c for c in cands if not any(t == c for _, t in locked)] or list(cands)
    return top[0], True, P


def ordered(units):
    out = []
    for c in CANTON_ORDER:
        part = [u for u in units if u[0] == c]
        if not part:
            continue
        xs, ys = [u[2] for u in part], [u[3] for u in part]
        x0, y0 = min(xs), min(ys)
        span = max(max(xs) - x0, max(ys) - y0) or 1.0
        out += sorted(part, key=lambda u: (hilbert(int((u[2] - x0) / span * 1023), int((u[3] - y0) / span * 1023)), u[1]))
    return out


def layout():
    """各區席次依人口：用 2023 年各州國民院席次（聯邦依常住人口分配）加總到 7 區，再最大餘數分單一、複數。"""
    import json
    seats = json.load(open(os.path.join(HERE, "資料", "州席次.json"), encoding="utf-8"))["2023"]
    us = [u for u in load("2023") if u[6] != ABROAD]
    reg_of = {u[0]: u[6] for u in us}
    w = {}
    for c, n in seats.items():
        w[reg_of[c]] = w.get(reg_of[c], 0) + n
    quota = sum(u[4] for u in us) / SMD_TOTAL
    return largest_remainder(w, SMD_TOTAL), largest_remainder(w, LIST_TOTAL), quota


SMD_N, LIST_M, QUOTA = layout()


def split_big(units):
    out = []
    for u in units:
        k = max(1, math.ceil(u[4] / (QUOTA * 0.5)))
        if k == 1:
            out.append(u)
        else:
            out += [(u[0], f"{u[1]}#{i + 1}", u[2], u[3], u[4] / k, {c: v / k for c, v in u[5].items()}, u[6])
                    for i in range(k)]
    return out


def cut(rows, n, shift=False):
    target = sum(u[4] for u in rows) / n
    if shift and n > 1:
        acc, k = 0, 0
        while acc < target / 2:
            acc += rows[k][4]
            k += 1
        rows = rows[k:] + rows[:k]
    out, cur, acc = [], [], 0
    for u in rows:
        cur.append(u)
        acc += u[4]
        if acc >= target * (len(out) + 1) - u[4] / 2 and len(out) < n - 1:
            out.append(cur)
            cur = []
    out.append(cur)
    assert len(out) == n and all(out)
    return out


def single_seats(units, types=TYPES, k=3, shift=False):
    out, by, detail = {}, {}, []
    st = {"循環": 0, "第一偏好過半": 0, "非第一偏好第一名當選": 0, "跨州選區": 0}
    dom = split_big([u for u in units if u[6] != ABROAD])
    for reg in REGIONS:
        for part in cut(ordered([u for u in dom if u[6] == reg]), SMD_N[reg], shift):
            d = {}
            for u in part:
                for p, v in u[5].items():
                    d[p] = d.get(p, 0) + v
            cants = {u[0] for u in part}
            cands = [p for p in d if p in POS and d[p] > 0 and (p not in LOCAL or cants & set(LOCAL[p]))]
            g = voter_groups(cands, types)
            w8 = lambda s, d=d: d.get(s, 0)
            finals = _finals_for({p: d[p] for p in cands}, k,
                                 lambda f, g=g, w8=w8: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 {p: pos(p) for p in POS}, withdraw=True)
            w, cyc, _ = pairwise_winner(finals, g, w8)
            out[w] = out.get(w, 0) + 1
            by.setdefault(reg, {})
            by[reg][w] = by[reg].get(w, 0) + 1
            tot = sum(d.values())
            st["循環"] += cyc
            st["第一偏好過半"] += d[w] > tot / 2
            st["非第一偏好第一名當選"] += w != max(cands, key=lambda p: d[p])
            st["跨州選區"] += len(cants) > 1
            detail.append((reg, part, w, tuple(sorted(finals)), sorted(cants)))
    return out, st, by, detail


LIST_BY = {}     # 最近一次 list_seats 的各區複數席次


def list_seats(units):
    agg = {}
    for u in units:
        r = agg.setdefault(u[6], {})
        for p, v in u[5].items():
            r[p] = r.get(p, 0) + v
    abroad = agg.pop(ABROAD, {})
    dom = {r: sum(agg[r].values()) for r in REGIONS}
    D = sum(dom.values())
    out = {}
    LIST_BY.clear()
    for reg in REGIONS:
        d = dict(agg[reg])
        for p, v in abroad.items():
            d[p] = d.get(p, 0) + v * dom[reg] / D
        o = d.pop("其他", 0)
        for i in range(5):
            d[f"其他{i}"] = o / 5
        for p, n in sainte_lague(d, LIST_M[reg]).items():
            key = "其他" if p.startswith("其他") else p
            out[key] = out.get(key, 0) + n
            if n:
                LIST_BY.setdefault(reg, {})
                LIST_BY[reg][key] = LIST_BY[reg].get(key, 0) + n
    return out


def head_of_gov(total):
    parties = sorted(p for p, n in total.items() if n and p in POS)
    groups = [(p, 1.0, rank_from(p, parties, BALANCED)) for p in parties]
    w, cyc, P = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    if cyc:   # 平手（02 §1）：沒有輸給任何人的準人選中，把他排第一的議員較多者；再依名稱
        unbeaten = [a for a in parties if not any(P[(b, a)] > P[(a, b)] for b in parties if b != a)]
        if unbeaten:
            w = max(unbeaten, key=lambda p: (total[p], p))
    duel = {b: (round(P[(w, b)]), round(P[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=NEED):
    d = lambda p: sum((w * (x - y)) ** 2 for w, x, y in zip(BALANCED, pos(p), pos(pm))) ** 0.5
    seq, acc = [], 0
    for p in sorted((p for p in total if total[p] and p in POS), key=lambda p: (d(p), p)):
        seq.append(p)
        acc += total[p]
        if acc >= need:
            break
    return seq, acc


def national(units):
    t = {}
    for u in units:
        for p, v in u[5].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    return {p: 100 * v / s for p, v in t.items()}


def run(y, types=TYPES, k=3, shift=False, units=None):
    CUR[0] = y if isinstance(y, str) else "2023"
    units = units or load(y)
    smd, st, by, detail = single_seats(units, types, k, shift)
    lst = list_seats(units)
    total = {p: smd.get(p, 0) + lst.get(p, 0) for p in set(smd) | set(lst)}
    return units, smd, lst, total, st, by, detail


def fmt(d):
    return "、".join(f"{k} {v}" for k, v in sorted(d.items(), key=lambda x: (-x[1], x[0])) if v)


# 民調：Sotomo（RTS 委託、SRG 選舉晴雨表）2026-09-10～23，n＝25,092。「其他」5.5% 由其餘小黨依 2023 比例分。
POLL_SOTOMO = {"SVP": 29.9, "SP": 19.3, "FDP": 13.3, "Mitte": 12.6, "Grüne": 10.3, "GLP": 7.1, "EVP": 2.0}
POLL_OTHER = 5.5


def scale_to_poll(units, targets, other):
    """依全國目標得票%縮放各市鎮（地理形狀保留）；沒有目標的小黨共用一個係數，合計＝other。"""
    nat = national(units)
    rest = sum(v for p, v in nat.items() if p not in targets)
    f = {p: targets[p] / nat[p] for p in targets}
    fo = other / rest
    out = []
    for u in units:
        t = sum(u[5].values())
        nv = {p: v * f.get(p, fo) for p, v in u[5].items()}
        s = sum(nv.values()) or 1
        out.append(u[:5] + ({p: v * t / s for p, v in nv.items()},) + u[6:])
    return out


def report(label, y, units=None):
    units, smd, lst, total, st, by, detail = run(y, units=units)
    w, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, w)
    print(f"\n## {label}")
    print("得票%：", "、".join(f"{k} {v:.1f}" for k, v in sorted(national(units).items(), key=lambda x: -x[1]) if v >= 0.3))
    if y in ACTUAL and units is None:
        print("實際 200：", fmt(ACTUAL[y]))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("全院 200：", fmt(total))
    print(f"行政首長：{w}；循環 {cyc}；對決：", "、".join(f"對{b} {a}:{c}" for b, (a, c) in duel.items()))
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(f'{p} {total[p]}' for p in seq)}＝{acc}")
    print("    各區單一：", "；".join(f"{r}（{SMD_N[r]}）{fmt(c)}" for r, c in by.items()))
    print("    各區複數：", "；".join(f"{r}（{LIST_M[r]}）{fmt(LIST_BY[r])}" for r in REGIONS if r in LIST_BY))
    combos = {}
    for d in detail:
        combos["／".join(d[3])] = combos.get("／".join(d[3]), 0) + 1
    print("    決選三人：", sorted(combos.items(), key=lambda x: -x[1])[:6])


# 無競爭當選的一席州（BFS 無票）：1999 OW（CVP）、2007 NW（FDP）
TACIT = {"1999": {"OW": "CVP"}, "2007": {"NW": "FDP"}}


def current_rules(y):
    """現行：26 州各自 Hagenbach-Bischoff（d'Hondt），不含名單聯合；一席州取最高票黨。州席次取 BFS 當屆當選總數。"""
    import json
    seats = json.load(open(os.path.join(HERE, "資料", "州席次.json"), encoding="utf-8"))[y]
    out = {}
    for c, n in seats.items():
        v = {}
        for u in load(y):
            if u[0] == c:
                for p, x in u[5].items():
                    v[p] = v.get(p, 0) + x
        if not v:                      # 無競爭當選（tacit election），資料無票
            out[TACIT[y][c]] = out.get(TACIT[y][c], 0) + n
            continue
        if n > 1:                      # 「其他」是多個小黨的合計；一席州的「其他」是單一黨（例：2015 OW 的 CSP）
            v.pop("其他", None)
        got = {p: 0 for p in v}
        for _ in range(n):
            p = max(v, key=lambda p: v[p] / (got[p] + 1))
            got[p] += 1
        for p, k in got.items():
            if k:
                out[p] = out.get(p, 0) + k
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("單一 120 各區：", SMD_N)
    print("複數 80 各區 M：", LIST_M)
    if "--current" in sys.argv:
        for y in YEARS:
            print(y, "現行重算：", fmt(current_rules(y)), "｜實際：", fmt(ACTUAL[y]))
        return
    if "--sweep" in sys.argv:
        for label, types in (("全部重經濟", [(1.0, 1.0, 0.5)]), ("全部重開放保守", [(1.0, 0.5, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            _, smd, _, total, _, _, _ = run("2023", types)
            print(f"{label} 2023：單一 {fmt(smd)}；全院 {fmt(total)}；首長 {head_of_gov(total)[0]}")
        _, smd, _, total, _, _, _ = run("2023", shift=True)
        print(f"2023 切點平移半區：單一 {fmt(smd)}；首長 {head_of_gov(total)[0]}")
        return
    if "--projection" in sys.argv:     # 第 3 屆推估：沒有選區層級的民調或趨勢，暫以 2023 得票示意
        report("推估第 3 屆（暫以 2023-10 得票）", "2023")
        return
    if "--poll" in sys.argv:           # 2023 市鎮地理縮放到全國民調
        report("民調 Sotomo 2026-09", "2023", scale_to_poll(load("2023"), POLL_SOTOMO, POLL_OTHER))
        return
    report("2023-10 國民院選舉", "2023")
    report("2019-10 國民院選舉", "2019")
    report("2015-10 國民院選舉", "2015")
    for y in ("2007", "2003", "1999"):
        report(f"{y}-10 國民院選舉（經典）", y)


if __name__ == "__main__":
    main()
