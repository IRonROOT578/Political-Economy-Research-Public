"""塞爾維亞一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12），改假設就重跑，不要手改表。

    python 生態模型.py              # 2026-10 國會選舉重算（含 2023-12）
    python 生態模型.py --sweep      # 敏感度

得票：RIK 逐投票所名單票，_build_rs.py → 資料/rs-2026.csv（8,392 所）、rs-2023.csv（8,273 所）。
區：4 個統計區（貝爾格勒、伏伊伏丁那、舒馬迪亞與西部、南與東部）；國外與監所併貝爾格勒，科索沃區的投票所併南與東部。
單一 150 依有效票分到 4 區（最大餘數），區內依「行政區 → 市鎮 → 投票所」順序連續切成票數相近的選區；前 3 名兩兩對決。
複數 100：同 4 區，聖拉古、無法定門檻；族裔名單不加成。
全院 250；過半 126。
偏好：二維（政權軸：反 SNS 執政聯盟 −1 … 親 SNS +1；文化：自由派、公民 −1 … 民族保守 +1）。每黨選民分三型。
行政首長：全院記名排名投票，孔多賽完成法；須 ≥126。
現行制度對照（--current）：全國一區 d'Hondt、3% 門檻、族裔名單免門檻且商數 ×1.35。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 位置（政權軸、文化軸），見 12 §2。只在單一屆出現的名單放 POS_BY_YEAR
POS = {
    "學生名單": (-0.8, 0.25),       # 2025 學運後的反執政名單；文化中間偏保守
    "SNS": (0.9, 0.45),             # 前進黨領銜的執政聯盟名單
    "SPS": (0.6, 0.35),             # 社會黨，SNS 的長期盟友
    "本真右派": (-0.3, 0.9),        # 新 DSS 等民族保守派
    "歐洲塞爾維亞": (-0.85, -0.75), # 親歐自由派（前 SPN 一部分）
    "PSS": (0.4, 0.3),
    "俄羅斯黨": (0.5, 0.95),
    "VMSZ": (0.55, -0.25),          # 伏伊伏丁那匈牙利族聯盟，與 SNS 合作
    "SPP": (0.5, -0.35),            # 桑賈克波士尼亞族，與 SNS 合作
    "SDP": (0.4, -0.4),             # 桑賈克波士尼亞族
    "SDA": (-0.4, -0.45),           # 桑賈克波士尼亞族，反對派
    "阿爾巴尼亞聯盟": (-0.5, -0.55),# 普雷舍沃谷阿爾巴尼亞族
}
POS_BY_YEAR = {2023: {
    "SPN": (-0.8, -0.4),            # 塞爾維亞反暴力（親歐反對派大聯合）
    "NADA": (-0.4, 0.85), "NO": (-0.2, 0.95), "MI-GLAS": (-0.1, 0.7), "SRS": (0.4, 1.0),
    "NS": (-0.6, 0.3), "DJB": (-0.6, -0.2), "LDP": (-0.7, -0.9), "SNZ": (0.0, -0.6),
    "ZBR": (0.2, -0.4), "ADA": (-0.5, -0.55),
}}
MINORITY_LISTS = {"VMSZ", "SPP", "SDP", "SDA", "阿爾巴尼亞聯盟", "俄羅斯黨", "ADA", "ZBR"}
TYPES = [(0.35, 1.0, 0.5), (0.35, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.3, 0.3)), (0.5, (0.2, 0.3))]
BALANCED = (0.8, 0.8)
REGIONS = ["貝爾格勒", "伏伊伏丁那", "舒馬迪亞與西部", "南與東部"]
UNITS = {k: k for k in REGIONS}
SMD_TOTAL, LIST_TOTAL, NEED = 150, 100, 126
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
ACTUAL = {2026: "學生名單 140、SNS 103、族裔名單 7（250）；首長學生名單",
          2023: "SNS 129、SPN 65、SPS 18、NADA 13、MI-GLAS 13、VMSZ 6、其他族裔 6（250）；首長 SNS（SNS＋SPS＋族裔）"}
_UNITS = {}
CUR = [2026]


def cur_pos():
    p = dict(POS)
    p.update(POS_BY_YEAR.get(CUR[0], {}))
    return p


def prefs():
    p = cur_pos()
    return Prefs(p, {k: ("反對" if v[0] < 0 else "執政") for k, v in p.items()}, BETA, SPREAD, ALPHA)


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


def units(year=2026):
    """[(區, (行政區, 市鎮, 投票所), 0, 0, 有效票, {黨: 票})]，依檔案順序。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"rs-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][5:]
        _UNITS[year] = [(r[0], (r[1], r[2], r[3]), 0, 0, int(r[4]), {c: int(x) for c, x in zip(cols, r[5:]) if int(x)})
                        for r in rows[1:]]
    return _UNITS[year]


def layout():
    v = {}
    for u in units(2026):
        v[u[0]] = v.get(u[0], 0) + u[4]
    return largest_remainder(v, SMD_TOTAL), largest_remainder(v, LIST_TOTAL)


SMD_N, LIST_M = layout()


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
    if len(top) > 1:   # 平手（例 44:44）：02 的平手規則——把他排第一的票較多者為先，再依名稱，結果不隨集合順序變
        first = {c: 0.0 for c in top}
        for src, w, order in groups:
            r = [c for c in order if c in cands]
            if r and r[0] in first:
                first[r[0]] += weight(src) * w
        top.sort(key=lambda c: (-first[c], c))
    return top[0], True, P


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


def single_seats(us, types=TYPES, shift=False):
    out, by = {}, {}
    st = {"循環": 0, "非第一偏好第一名當選": 0, "第一偏好過半": 0}
    for k in UNITS:
        for part in cut([u for u in us if u[0] == k], SMD_N[k], shift):
            d = {}
            for u in part:
                for p, v in u[5].items():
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
        d = agg.setdefault(u[0], {})
        for p, v in u[5].items():
            d[p] = d.get(p, 0) + v
    out = {}
    for reg, m in LIST_M.items():
        d = dict(agg[reg])
        o = d.pop("其他", 0)
        for i in range(5):
            d[f"其他{i}"] = o / 5   # 「其他」視為 5 張小名單
        for p, n in sainte_lague(d, m).items():
            key = "其他" if p.startswith("其他") else p
            out[key] = out.get(key, 0) + n
    return out


def head_of_gov(total):
    parties = [p for p, n in total.items() if n and p in cur_pos()]
    pr = prefs()
    groups = [(p, 1.0, pr.rank(pr.pos[p], p, parties, BALANCED)) for p in parties]
    w, cyc, Pw = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    duel = {b: (round(Pw[(w, b)]), round(Pw[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=NEED):
    return prefs().coalition({p: n for p, n in total.items() if p in cur_pos()}, pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[5].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    return {p: v / s for p, v in t.items()}


def scale(us, target):
    base = national(us)
    return [(u[0], u[1], u[2], u[3], u[4], {p: v * target.get(p, 0) / base[p] if base.get(p) else 0 for p, v in u[5].items()})
            for u in us]


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def chamber(us, types=TYPES, shift=False):
    smd, st, by = single_seats(us, types, shift)
    lst = list_seats(us)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, by


def president(us, types=TYPES):
    """直選總統（top-3 孔多賽）：民意層＝國會名單票（政黨層級），參選方層同單一選區。"""
    fp = {p: v for p, v in national(us).items() if p in cur_pos()}
    g = voter_groups(list(fp), types)
    w8 = lambda s: fp.get(s, 0)
    finals = _finals_for(fp, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0], cur_pos(), withdraw=True)
    w, cyc, P = pairwise_winner(finals, g, w8)
    duel = {b: round(100 * P[(w, b)] / (P[(w, b)] + P[(b, w)]), 1) for b in finals if b != w}
    return w, finals, duel


def current_rules(us):
    """現行：全國一區 d'Hondt、3% 門檻（依有效票）、族裔名單免門檻且商數 ×1.35。"""
    t = {}
    for u in us:
        for p, v in u[5].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    w = {p: v * (1.35 if p in MINORITY_LISTS else 1) for p, v in t.items()
         if p != "其他" and (v >= 0.03 * s or p in MINORITY_LISTS)}
    got = {p: 0 for p in w}
    for _ in range(250):
        k = max(w, key=lambda p: w[p] / (got[p] + 1))
        got[k] += 1
    return {p: n for p, n in got.items() if n}


def report(label, us):
    smd, lst, total, st, by = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{k}（{SMD_N[k]}）{fmt(by.get(k, {}))}" for k in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    w, finals, pd = president(us)
    print(f"總統（以本屆名單票推估）：前三 {'、'.join(finals)}；勝者 {w}；對決 {pd}")
    print("現行規則重算：", fmt(current_rules(us)))
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        us = units(2026)
        for label, types in (("基準", TYPES), ("全部重政權軸", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {head_of_gov(a[2])[0]} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} | | |")
        nat = national(us)
        for dd in (-10, -6, -3, 3):
            t = dict(nat)
            t["學生名單"] += dd / 100
            t["SNS"] -= dd / 100
            smd, _, total, _, _ = chamber(scale(us, t))
            print(f"| 學生名單 {dd:+d}／SNS {-dd:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    for y, label in ((2026, "2026-10 國會選舉"), (2023, "2023-12 國會選舉")):
        CUR[0] = y
        print()
        print("實際：", ACTUAL[y])
        report(label, units(y))


if __name__ == "__main__":
    main()
