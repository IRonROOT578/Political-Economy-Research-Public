"""蒙古一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12），改假設就重跑，不要手改表。

    python 生態模型.py              # 2024-06 國家大呼拉爾選舉重算
    python 生態模型.py --sweep      # 敏感度

得票：維基百科逐選區候選人得票（原出處 GEC 公報），_build_mn.py → 資料/mn-2024.csv（13 選區）、mn-2024-比例.csv（全國比例票）。
政黨層級：各黨在選區的支持度＝該黨候選人得票合計 ÷ 應選（全額連記每人可投「應選」票），再依全國比例票等比縮放到全國比例。
區：5 區（西部：現行第 2、3 區；杭愛：第 1、4 區；中部：第 5、7 區；東部：第 6 區；烏蘭巴托：第 8–13 區）。
單一 76 依現行 78 席的選區配額分到 5 區（最大餘數）；資料只到 13 個現行選區，區內依選區順序切，
超過半個選區的現行選區按比例拆成等分（各份政黨比例相同，所以同一現行選區的單一席次由同一黨拿下）；前 3 名兩兩對決。
複數 50：同 5 區，聖拉古、無法定門檻。
全院 126；過半 64。
偏好：二維（經濟：左 −1 … 右 +1；建制：反建制、改革 −1 … 建制 +1）。每黨選民分三型。
行政首長：全院記名排名投票，孔多賽完成法；須 ≥64。組閣從首長往外依政策距離加到 ≥64。
總統：直選 top-3 孔多賽，以全國比例票（政黨層級）推估。
現行制度對照：選區席依實際當選數；比例 48 席：門檻 4%（兩黨聯盟 5%），名額＝全部有效比例票的占比 × 48 取整，
餘額依餘數大小輪流給過門檻的黨（重現官方 18／16／6／4／4）。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 位置（經濟軸、建制軸），見 12 §2
POS = {
    "MPP": (-0.1, 0.8),             # 蒙古人民黨
    "DP": (0.4, 0.5),               # 民主黨
    "HUN": (0.2, -0.5),             # HUN 黨（改革派）
    "國家聯盟": (-0.4, 0.1),        # 蒙古人民革命黨＋蒙古綠黨
    "公民意志－綠黨": (-0.1, -0.5),
    "新聯合聯盟": (0.3, -0.6),     # 小黨聯盟；位置把握低
    "真理與正義黨": (0.3, -0.7),
}
POS_BY_YEAR = {}
COALITION_PARTIES = {"國家聯盟": 2, "新聯合聯盟": 2}   # 比例門檻：一般 4%、兩黨聯盟 5%、三黨以上 7%
CORDON = set()
TYPES = [(0.35, 1.0, 0.5), (0.35, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (0.0, -0.2)), (0.5, (0.0, 0.3))]
BALANCED = (0.8, 0.8)
REGIONS = ["西部", "杭愛", "中部", "東部", "烏蘭巴托"]
CURRENT_SEATS = {"西部": 13, "杭愛": 17, "中部": 17, "東部": 7, "烏蘭巴托": 24}   # 現行 78 選區席
SMD_TOTAL, LIST_TOTAL, NEED = 76, 50, 64
LIST_TOTAL_CUR = 48
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
ACTUAL = {2024: "MPP 68（選區 50、比例 18）、DP 42（26、16）、HUN 8（2、6）、國家聯盟 4、公民意志－綠黨 4；"
                "首長 MPP（MPP＋DP＋HUN 大聯合；2025 年 DP 退出）"}
_UNITS = {}
CUR = [2024]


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


def read(year):
    with open(os.path.join(HERE, "資料", f"mn-{year}.csv"), encoding="utf-8") as f:
        rows = list(csv.reader(f))
    k = (len(rows[0]) - 4) // 2
    cols = rows[0][4:4 + k]
    con = [(r[0], int(r[1]), r[2], int(r[3]), {c: int(x) for c, x in zip(cols, r[4:4 + k])},
            {c: int(x) for c, x in zip(cols, r[4 + k:])}) for r in rows[1:]]
    with open(os.path.join(HERE, "資料", f"mn-{year}-比例.csv"), encoding="utf-8") as f:
        pr = {r[0]: (int(r[1]), int(r[2]), int(r[3]), int(r[4])) for r in list(csv.reader(f))[1:]}
    return con, pr


def units(year=2024):
    """[(區, 區, 區, 選區號, 範圍, 選民數估計, {黨: 支持})]：候選人得票 ÷ 應選，再縮放到全國比例票占比。"""
    if year not in _UNITS:
        con, pr = read(year)
        raw = [(r[0], r[1], r[2], {p: v / r[3] for p, v in r[4].items()}) for r in con]
        tot = {}
        for r in raw:
            for p, v in r[3].items():
                tot[p] = tot.get(p, 0) + v
        T, P = sum(tot.values()), sum(x[0] for x in pr.values())
        f = {p: (pr[p][0] / P) / (tot[p] / T) if tot.get(p) else 0 for p in tot}
        out = []
        for reg, n, area, d in raw:
            w = {p: v * f[p] for p, v in d.items() if v * f[p] > 0}
            s = sum(w.values())
            out.append((reg, reg, reg, n, area, sum(d.values()), {p: v * sum(d.values()) / s for p, v in w.items()}))
        _UNITS[year] = out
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


def current_rules(year=2024):
    """現行：選區席＝實際全額連記當選數；比例 48 席依官方算法（見檔頭）。"""
    con, pr = read(year)
    out = {}
    for r in con:
        for p, n in r[5].items():
            if n:
                out[p] = out.get(p, 0) + n
    P = sum(x[0] for x in pr.values())
    ok = {p: x[0] for p, x in pr.items() if p != "其他"
          and x[0] >= P * {1: 0.04, 2: 0.05}.get(COALITION_PARTIES.get(p, 1), 0.07)}
    q = {p: v * LIST_TOTAL_CUR / P for p, v in ok.items()}
    got = {p: int(x) for p, x in q.items()}
    order = sorted(q, key=lambda p: q[p] - int(q[p]), reverse=True)
    i = 0
    while sum(got.values()) < LIST_TOTAL_CUR:
        got[order[i % len(order)]] += 1
        i += 1
    for p, n in got.items():
        out[p] = out.get(p, 0) + n
    return out, got


def president(us, types=TYPES):
    """直選總統（top-3 孔多賽）：民意層＝全國比例票（政黨層級），參選方層同單一選區。"""
    fp = {p: v for p, v in national(us).items() if p in cur_pos()}
    g = voter_groups(list(fp), types)
    w8 = lambda s: fp.get(s, 0)
    finals = _finals_for(fp, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0], cur_pos(), withdraw=True)
    w, cyc, P = pairwise_winner(finals, g, w8)
    duel = {b: round(100 * P[(w, b)] / (P[(w, b)] + P[(b, w)]), 1) for b in finals if b != w}
    return w, finals, duel


def report(label, us, year):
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
    w, finals, pd = president(us)
    print(f"總統（以本屆比例票推估）：前三 {'、'.join(finals)}；勝者 {w}；對決 {pd}")
    print("現行規則重算：", fmt(current_rules(year)[0]))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        us = units(2024)
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重建制軸", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            pm = head_of_gov(a[2])[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(coalition(a[2], pm)[0])} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} | | |")
        keep = dict(POS)
        for label, upd in (("MPP、DP 建制程度相同（0.6）", {"MPP": (-0.1, 0.6), "DP": (0.4, 0.6)}),
                           ("MPP 經濟移到 0.1", {"MPP": (0.1, 0.8)})):
            POS.update(upd)
            a = chamber(us)
            pm = head_of_gov(a[2])[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(coalition(a[2], pm)[0])} |")
            POS.clear()
            POS.update(keep)
        nat = national(us)
        for a, b, dd in (("MPP", "DP", -3), ("MPP", "DP", 3), ("HUN", "MPP", 3)):
            t = dict(nat)
            t[a] += dd / 100
            t[b] -= dd / 100
            r = chamber(scale(us, t))
            pm = head_of_gov(r[2])[0]
            print(f"| {a} {dd:+d}／{b} {-dd:+d} 點 | {fmt(r[0])} | {fmt(r[2])} | 首長 {pm}；{'＋'.join(coalition(r[2], pm)[0])} |")
        return
    print()
    print("實際：", ACTUAL[2024])
    report("2024-06 國家大呼拉爾選舉", units(2024), 2024)


if __name__ == "__main__":
    main()
