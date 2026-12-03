"""斯洛維尼亞一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12），改假設就重跑，不要手改表。

    python 生態模型.py              # 2026-03 國民大會選舉重算
    python 生態模型.py --sweep      # 敏感度

得票：國家選舉委員會（DVK）逐投票所名單票（volitve.dvk-rs.si/dz2026/data），_build_dz.py → 資料/dz-2026.csv
（3,085 個投票所＋88 個「郵寄與其他」單位；全國有效票 1,179,769，與官方一致）。
區：現行 8 個選舉單位。單一 54 依有效票分到 8 個單位（最大餘數），單位內依「選區 → 投票所號」順序連續切成票數相近的選區。
複數 34：8 個單位合成 4 區（西北、盧布爾雅那、中東、東北），聖拉古、無法定門檻。
少數民族：義大利族、匈牙利族各 1 席（另有選民名冊；本模型不從政黨票推估，固定列出，不參與首長排序）。
全院 90＝單一 54＋複數 34＋少數民族 2；過半 46。
偏好：二維（經濟：左 −1 … 右 +1；文化：自由派 −1 … 民族保守 +1）。每黨選民分三型。
行政首長：全院記名排名投票，孔多賽完成法；須 ≥46。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 名單代號 → 本夾政黨名
PARTY = {"SVOBODA": "自由運動", "SDS": "民主黨", "NSi, SLS, FOKUS": "新斯洛維尼亞聯盟", "SD": "社民黨",
         "DEMOKRATI.": "民主人士", "LEVICA IN VESNA": "左翼與春天", "RESNI.CA": "真相黨", "PREROD": "重生",
         "PIRATI": "海盜黨", "SNS": "民族黨"}
# 2026 的位置（經濟、文化）。見 12 §2
POS = {
    "左翼與春天": (-0.85, -0.75),   # 左翼黨與綠黨「春天」的聯合名單
    "社民黨": (-0.5, -0.35),
    "海盜黨": (-0.25, -0.75),
    "重生": (-0.35, -0.05),          # 2026 新黨，中間偏左
    "自由運動": (-0.2, -0.6),        # 2022–26 執政的自由派大黨
    "真相黨": (-0.2, 0.55),          # 反建制民粹：經濟偏左、文化保守
    "民主人士": (0.3, 0.2),          # 2025 年自民主黨分出的中右派
    "新斯洛維尼亞聯盟": (0.4, 0.55), # 新斯洛維尼亞（基督教民主）、人民黨、FOKUS 的聯合名單
    "民主黨": (0.4, 0.85),           # 民族保守的右派大黨
    "民族黨": (0.05, 0.95),
}
MINORITY = {"義大利族代表": 1, "匈牙利族代表": 1}
TYPES = [(0.35, 1.0, 0.5), (0.35, 0.5, 1.0), (0.30, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.3, 0.3)), (0.5, (0.2, 0.0))]
BALANCED = (0.8, 0.8)
UNITS = {1: "克拉尼", 2: "波斯托伊納", 3: "盧布爾雅那中心", 4: "盧布爾雅那貝日格拉德", 5: "采列", 6: "新梅斯托", 7: "馬里博爾", 8: "普圖伊"}
LIST_REGION = {1: "西北", 2: "西北", 3: "盧布爾雅那", 4: "盧布爾雅那", 5: "中東", 6: "中東", 7: "東北", 8: "東北"}
REGIONS = ["西北", "盧布爾雅那", "中東", "東北"]
SMD_TOTAL, LIST_TOTAL, NEED = 54, 34, 46
BLOC = {p: ("自由派" if POS[p][1] < 0 else "保守派") for p in POS}
BETA, SPREAD, ALPHA = 0.0, 0.0, {}
ACTUAL = {2026: ("自由運動 29、民主黨 28、新斯洛維尼亞聯盟 9、社民黨 6、民主人士 6、左翼與春天 5、真相黨 5、少數民族 2（90）",
                 "選後組閣協商中（本檔不寫個人名）")}
_UNITS = {}


def prefs():
    return Prefs(POS, BLOC, BETA, SPREAD, ALPHA)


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
    """[(選舉單位, (選區, 投票所), 0, 0, 有效票, {黨: 票})]，依檔案順序（單位 → 選區 → 投票所）。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"dz-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][5:]
        out = []
        for r in rows[1:]:
            v = {}
            for c, x in zip(cols, r[5:]):
                p = PARTY.get(c, "其他")
                v[p] = v.get(p, 0) + int(x)
            out.append((int(r[0]), (int(r[1]), r[2]), 0, 0, int(r[4]), v))
        _UNITS[year] = out
    return _UNITS[year]


def layout():
    v = {}
    for u in units(2026):
        v[u[0]] = v.get(u[0], 0) + u[4]
    reg = {}
    for k, n in v.items():
        reg[LIST_REGION[k]] = reg.get(LIST_REGION[k], 0) + n
    return largest_remainder(v, SMD_TOTAL), largest_remainder({r: reg[r] for r in REGIONS}, LIST_TOTAL)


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
            cands = [p for p in d if p in POS and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s: d.get(s, 0)
            # 參選方層：新制誘因下相鄰政黨的共同提名、高票讓低票與退選（shared/tools/參選判定.py）
            finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 POS, withdraw=True)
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
        d = agg.setdefault(LIST_REGION[u[0]], {})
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
    parties = [p for p, n in total.items() if n and p in POS]
    pr = prefs()
    groups = [(p, 1.0, pr.rank(pr.pos[p], p, parties, BALANCED)) for p in parties]
    w, cyc, Pw = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    duel = {b: (round(Pw[(w, b)]), round(Pw[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=NEED):
    return prefs().coalition({p: n for p, n in total.items() if p in POS}, pm, need, BALANCED)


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
    total.update(MINORITY)
    return smd, lst, total, st, by


def president(us, types=TYPES):
    """直選總統（top-3 孔多賽）：民意層＝國會名單票（政黨層級），參選方層同單一選區。"""
    fp = {p: v for p, v in national(us).items() if p in POS}
    g = voter_groups(list(fp), types)
    w8 = lambda s: fp.get(s, 0)
    finals = _finals_for(fp, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0], POS, withdraw=True)
    w, cyc, P = pairwise_winner(finals, g, w8)
    duel = {b: round(100 * P[(w, b)] / (P[(w, b)] + P[(b, w)]), 1) for b in finals if b != w}
    return w, finals, duel


def report(label, us):
    smd, lst, total, st, by = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各單位：", "；".join(f"{UNITS[k]}（{SMD_N[k]}）{fmt(by.get(k, {}))}" for k in UNITS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print("少數民族 2：", fmt(MINORITY))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL + 2}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    w, finals, pd = president(us)
    print(f"總統（以本屆名單票推估）：前三 {'、'.join(finals)}；勝者 {w}；對決 {pd}")
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", {UNITS[k]: n for k, n in SMD_N.items()})
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    us = units(2026)
    if "--sweep" in sys.argv:
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            a = chamber(us, types)
            print(f"| {label} | {fmt(a[0])} | {fmt(a[2])} | 首長 {head_of_gov(a[2])[0]} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} | | |")
        nat = national(us)
        for dd in (-4, -2, 2, 4):
            t = dict(nat)
            t["自由運動"] += dd / 100
            t["民主黨"] -= dd / 100
            smd, _, total, _, _ = chamber(scale(us, t))
            print(f"| 自由運動 {dd:+d}／民主黨 {-dd:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    print("\n實際：", ACTUAL[2026][0])
    report("2026-03 國民大會選舉", us)


if __name__ == "__main__":
    main()
