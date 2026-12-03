"""比利時一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12），改假設就重跑，不要手改表。

    python 生態模型.py              # 2024-06 眾議院選舉重算（含 2019-05）
    python 生態模型.py --sweep      # 敏感度

得票：內政部逐市鎮名單票，_build_be.py → 資料/be-2024.csv（609 列）、be-2019.csv（599 列）。
區：3 區（弗拉芒、布魯塞爾、瓦隆），依 NIS 前綴；外交部特別投票區與旅外選民併入各自選區所屬的區。
單一 90 依現行 11 選區的席次（87／16／47）分到 3 區（最大餘數），區內依 NIS 市鎮代碼順序連續切成票數相近的選區；
超過半個選區的市鎮按比例拆成等分（資料只到市鎮）；前 3 名兩兩對決。
複數 60：同 3 區，聖拉古、無法定門檻。聖熱內絲-羅德地區 6 個便利市鎮投給布魯塞爾名單的票，複數名單算在布魯塞爾（第 63 條 §4），單一選區仍屬弗拉芒。
全院 150；過半 76。
偏好：二維（左右：經濟與文化合併，左 −1 … 右 +1；社群：聯邦、比利時統一 −1 … 邦聯、弗拉芒自治 +1）。每黨選民分三型。
行政首長：全院記名排名投票，孔多賽完成法；須 ≥76。
組閣排除防疫線政黨（VB、Chez Nous；2019 的 Parti Populaire）。兩種：最小過半（由近到遠加到 ≥76），以及兩個語言組各自過半（第 99 條部長語言對等下的實際組閣；也是特別多數法的條件）。
現行制度對照：11 選區各自 d'Hondt、各選區 5% 門檻。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 位置（左右軸、社群軸），見 12 §2。只在單一屆出現的名單放 POS_BY_YEAR
POS = {
    "N-VA": (0.6, 0.75),           # 弗拉芒民族主義、邦聯
    "VB": (0.95, 1.0),             # 弗拉芒獨立；其他黨的防疫線（cordon sanitaire）對象
    "CD&V": (0.15, 0.3),
    "Open Vld": (0.45, 0.15),
    "Vooruit": (-0.35, 0.1),       # 2021 前名 sp.a
    "Groen": (-0.6, 0.0),
    "PVDA-PTB": (-0.95, -0.5),     # 唯一的跨語區政黨
    "MR": (0.55, -0.4),
    "Les Engagés": (0.05, -0.45),  # 2022 前名 cdH
    "PS": (-0.65, -0.55),
    "Ecolo": (-0.5, -0.5),
    "DéFI": (0.15, -0.95),         # 布魯塞爾法語者權益
    "Chez Nous": (0.9, -0.2),      # 法語區極右
    "Voor U": (0.8, 0.4),
    "Blanco": (0.1, 0.2),
    "Collectif Citoyen": (-0.3, -0.4),
    "Team Fouad Ahidar": (-0.5, -0.5),
}
POS_BY_YEAR = {2019: {"Parti Populaire": (0.8, -0.3), "Listes Destexhe": (0.6, -0.6)},
               2014: {"Parti Populaire": (0.8, -0.3)}}
# 語言：只在一個語言組的政黨；跨語區的（PVDA-PTB、Blanco）依當選的區：弗拉芒 → 荷語，瓦隆、布魯塞爾 → 法語
LANG = {"N-VA": "荷", "VB": "荷", "CD&V": "荷", "Open Vld": "荷", "Vooruit": "荷", "Groen": "荷", "Voor U": "荷",
        "MR": "法", "Les Engagés": "法", "PS": "法", "Ecolo": "法", "DéFI": "法", "Chez Nous": "法",
        "Collectif Citoyen": "法", "Team Fouad Ahidar": "法", "Parti Populaire": "法", "Listes Destexhe": "法"}
# 防疫線：各黨一貫拒絕與極右組閣（實際行為，見 12 §3）；組閣時排除，除非首長本身是其中之一
CORDON = {"VB", "Chez Nous", "Parti Populaire"}
REGION_LANG = {"弗拉芒": "荷", "布魯塞爾": "法", "瓦隆": "法"}
TYPES = [(0.35, 1.0, 0.5), (0.35, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.2, 0.0)), (0.5, (0.3, 0.0))]
BALANCED = (0.8, 0.8)
REGIONS = ["弗拉芒", "布魯塞爾", "瓦隆"]
CURRENT_SEATS = {"弗拉芒": 87, "布魯塞爾": 16, "瓦隆": 47}   # 2024 現行 11 選區合計
SMD_TOTAL, LIST_TOTAL, NEED = 90, 60, 76
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
ACTUAL = {2024: "N-VA 24、VB 20、MR 20、PS 16、PVDA-PTB 15、Les Engagés 14、Vooruit 13、CD&V 11、Open Vld 7、Groen 6、"
                "Ecolo 3、DéFI 1；2025-02 首長 N-VA（N-VA＋MR＋Les Engagés＋Vooruit＋CD&V＝82），選後 239 天",
          2019: "N-VA 25、PS 20、VB 18、MR 14、Ecolo 13、CD&V 12、Open Vld 12、PVDA-PTB 12、Vooruit 9、Groen 8、"
                "Les Engagés 5、DéFI 2；2020-10 首長 Open Vld（7 黨＝88），選後 494 天",
          2014: "N-VA 33、PS 23、MR 20、CD&V 18、Open Vld 14、Vooruit（sp.a）13、Les Engagés（cdH）9、Groen 6、Ecolo 6、"
                "VB 3、PVDA-PTB 2、DéFI（FDF）2、Parti Populaire 1；2014-10 首長 MR（N-VA＋MR＋CD&V＋Open Vld＝85），選後 139 天"}
CURRENT = {2024: {"安特衛普": 24, "東弗拉芒": 20, "西弗拉芒": 16, "弗拉芒布拉班": 15, "林堡": 12, "布魯塞爾": 16,
                  "埃諾": 17, "列日": 14, "瓦隆布拉班": 5, "那慕爾": 7, "盧森堡": 4},
           2019: {"安特衛普": 24, "東弗拉芒": 20, "西弗拉芒": 16, "弗拉芒布拉班": 15, "林堡": 12, "布魯塞爾": 15,
                  "埃諾": 18, "列日": 15, "瓦隆布拉班": 5, "那慕爾": 6, "盧森堡": 4}}
CURRENT[2014] = dict(CURRENT[2019])
_UNITS = {}
CUR = [2024]


def cur_pos():
    p = dict(POS)
    p.update(POS_BY_YEAR.get(CUR[0], {}))
    return p


def prefs():
    p = cur_pos()
    return Prefs(p, {k: LANG.get(k, "跨") for k in p}, BETA, SPREAD, ALPHA)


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


def units(year=2024):
    """[(區, 名單區, 選區, NIS, 市鎮, 有效票, {黨: 票})]，依 NIS 順序。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"be-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][6:]
        _UNITS[year] = [(r[0], r[1], r[2], int(r[3]), r[4], int(r[5]), {c: int(x) for c, x in zip(cols, r[6:]) if int(x)})
                        for r in rows[1:]]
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


def lang_groups(smd_by, list_by):
    """{黨: {"荷": n, "法": n}}：單一席次依選區所在的區，複數依名單區。"""
    g = {}
    for by in (smd_by, list_by):
        for reg, d in by.items():
            for p, n in d.items():
                lg = LANG.get(p, REGION_LANG[reg])
                g.setdefault(p, {"荷": 0, "法": 0})[lg] += n
    return g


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


def coalition_double(total, pm, lg, need=NEED):
    """由近到遠加黨，直到全院 ≥need 且荷語、法語兩組各自過半；全院已過半後只加能補缺少那一組的黨。"""
    pr = prefs()
    nl = sum(v["荷"] for v in lg.values())
    fr = sum(v["法"] for v in lg.values())
    cands = [p for p in total if p in pr.pos and p != pm and total[p] and p not in CORDON]
    order = sorted(cands, key=lambda p: (-round(pr.utility(pr.pos[pm], pm, p, BALANCED), 12), -total[p], p))
    seq, acc = [pm], total[pm]
    g = dict(lg.get(pm, {"荷": 0, "法": 0}))
    ok = lambda: acc >= need and g["荷"] * 2 > nl and g["法"] * 2 > fr
    for p in order:
        if ok():
            break
        if acc >= need:
            lack = "荷" if g["荷"] * 2 <= nl else "法"
            if not lg.get(p, {}).get(lack):
                continue
        seq.append(p)
        acc += total[p]
        for k in ("荷", "法"):
            g[k] += lg.get(p, {}).get(k, 0)
    return seq, acc, g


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


def current_rules(us, year):
    """現行：11 選區各自 d'Hondt，門檻為該選區有效票的 5%。"""
    agg = {}
    for u in us:
        d = agg.setdefault(u[2], {})
        for p, v in u[6].items():
            d[p] = d.get(p, 0) + v
    out = {}
    for c, m in CURRENT[year].items():
        d = agg[c]
        s = sum(d.values())
        w = {p: v for p, v in d.items() if p != "其他" and v >= 0.05 * s}
        for p, n in dhondt(w, m).items():
            if n:
                out[p] = out.get(p, 0) + n
    return out


def report(label, us, year):
    smd, lst, total, st, sby, lby = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    lg = lang_groups(sby, lby)
    nl = sum(v["荷"] for v in lg.values())
    fr = sum(v["法"] for v in lg.values())
    cnl = sum(lg.get(p, {}).get("荷", 0) for p in seq)
    cfr = sum(lg.get(p, {}).get("法", 0) for p in seq)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{k}（{SMD_N[k]}）{fmt(sby.get(k, {}))}" for k in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("    各區：", "；".join(f"{k}（{LIST_M[k]}）{fmt(lby.get(k, {}))}" for k in REGIONS))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"語言組：荷語 {nl}、法語 {fr}")
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}；荷語組 {cnl}/{nl}、法語組 {cfr}/{fr}"
          f"（兩組各自過半：{'是' if cnl * 2 > nl and cfr * 2 > fr else '否'}）")
    dseq, dacc, dg = coalition_double(total, pm, lg)
    print(f"組閣（兩語言組各自過半）：{'＋'.join(dseq)}＝{dacc}；荷語組 {dg['荷']}/{nl}、法語組 {dg['法']}/{fr}")
    print("現行規則重算：", fmt(current_rules(us, year)))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        us = units(2024)
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重社群", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            pm = head_of_gov(a[2])[0]
            dseq = coalition_double(a[2], pm, lang_groups(a[4], a[5]))[0]
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {pm}；{'＋'.join(dseq)} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} | | |")
        nat = national(us)
        for a, b, dd in (("N-VA", "VB", -3), ("N-VA", "VB", 3), ("Les Engagés", "MR", -3), ("Les Engagés", "PS", -3)):
            t = dict(nat)
            t[a] += dd / 100
            t[b] -= dd / 100
            r = chamber(scale(us, t))
            pm = head_of_gov(r[2])[0]
            dseq = coalition_double(r[2], pm, lang_groups(r[4], r[5]))[0]
            print(f"| {a} {dd:+d}／{b} {-dd:+d} 點 | {fmt(r[0])} | {fmt(r[2])} | 首長 {pm}；{'＋'.join(dseq)} |")
        return
    for y, label in ((2024, "2024-06 眾議院選舉"), (2019, "2019-05 眾議院選舉"), (2014, "2014-05 眾議院選舉")):
        CUR[0] = y
        print()
        print("實際：", ACTUAL[y])
        report(label, units(y), y)


if __name__ == "__main__":
    main()
