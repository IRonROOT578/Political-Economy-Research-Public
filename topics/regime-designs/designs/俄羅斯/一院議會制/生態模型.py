"""俄羅斯一院議會制：得票 → 選制 → 席次 → 行政首長、組閣。

國會同一院總統制夾：國家杜馬 300＝單一 180（top-3 孔多賽）＋複數 120（11 區、聖拉古、無全國門檻）。
本夾只把行政改成由國會產生：全院 300 記名排名、孔多賽、≥151；30 日內無人 ≥151 時由兩兩對決第一名就任（預設值）；
撤換只能建設性更新（挑戰者在一對一中 ≥151）。

    python 生態模型.py            # 2026、2021、2016（經典）與推估第 3／5／8 屆
    python 生態模型.py --sweep    # 敏感度（選民類型、統一俄羅斯得票、異常區）
    python 生態模型.py --current  # 現行規則（225 名單、5% 門檻、最大餘數）重算名單席次

得票：杜馬名單票逐投票站彙整到區級選委會（ТИК，約 2,800 單位），../共用/資料/ru-YYYY.csv（../共用/_build_ru.py）。
官方計票有爭議，數字只定量級。2026 不含電子投票與烏克蘭被佔四州（資料源未公布）。
國外投票站只投名單：名單票按各區國內票等比分到 11 區（同保加利亞夾）。
單一 180：依 2021 選舉人分到 11 區（最大餘數），區內依「主體地理序 → ТИК」連續切成選舉人相近的選區（跨主體；
本制度沒有次國家政治層級，劃區不追隨行政界線）；選舉人超過半席的 ТИК 先等分。
偏好：二維（經濟：國家主導 −1 … 市場 +1；體制：自由派、親西方 −1 … 國家主義、威權 +1）。每黨選民分三型。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "共用", "資料")
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

UR, KP, LD, SR, NP = "統一俄羅斯", "俄羅斯聯邦共產黨", "俄羅斯自由民主黨", "公正俄羅斯", "新人"
POS = {
    UR: (0.2, 0.7),          # 執政黨：國家資本主義、強國家
    KP: (-0.8, 0.5),         # 國家主導經濟、蘇聯懷舊
    LD: (0.1, 0.9),          # 民族主義、民粹
    SR: (-0.6, 0.4),         # 中左、親體制
    NP: (0.6, -0.2),         # 市場、都市中產、溫和
    "亞博盧": (0.3, -0.9),    # 自由派、反戰
    "退休者黨": (-0.5, 0.1),
    "祖國": (-0.3, 0.9),
    "俄羅斯共產主義者": (-0.9, 0.6),
}
TYPES = [(0.4, 1.0, 0.5), (0.3, 0.5, 1.0), (0.3, 0.8, 0.8)]
OTHER_POS = [(0.5, (0.3, -0.4)), (0.5, (-0.3, 0.3))]
BALANCED = (0.8, 0.8)
BLOC = {KP: "左", SR: "左", "俄羅斯共產主義者": "左", UR: "右", LD: "右", "祖國": "右"}

REGIONS = ["莫斯科市", "中部北", "中部南", "西北", "伏爾加西", "伏爾加東", "南部", "北高加索", "烏拉爾", "西伯利亞西",
           "西伯利亞東與遠東"]
ABROAD = "國外"
SMD_TOTAL, LIST_TOTAL, NEED = 180, 120, 151
ACTUAL = {   # 現行 450＝名單 225（5% 門檻）＋單一 225
    2026: None,
    2021: {UR: 324, KP: 57, LD: 21, SR: 27, NP: 15, "祖國": 1, "成長黨": 1, "公民綱領": 1, "無黨籍": 5},
    2016: {UR: 343, KP: 42, LD: 39, SR: 23, "祖國": 1, "公民綱領": 1, "無黨籍": 1},
}


def prefs():
    return Prefs(POS, BLOC, 0.0, 0.0, {})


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


_UNITS = {}


def units(year):
    """[(區, (主體, ТИК), 0, 0, 選舉人, {黨: 票})]，依檔案順序。"""
    if year not in _UNITS:
        with open(os.path.join(DATA, f"ru-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][5:]
        _UNITS[year] = [(r[0], (r[1], r[2]), 0, 0, int(r[4]), {c: int(v) for c, v in zip(cols, r[5:]) if int(v)})
                        for r in rows[1:]]
    return _UNITS[year]


def layout():
    v = {}
    for u in units(2021):
        v[u[0]] = v.get(u[0], 0) + u[4]
    smd = largest_remainder(v, SMD_TOTAL)
    lst = largest_remainder(v, LIST_TOTAL)
    assert all(8 <= m <= 14 for m in lst.values()), lst
    return smd, lst


SMD_N, LIST_M = layout()
QUOTA = sum(u[4] for u in units(2021)) / SMD_TOTAL


def split_big(us):
    out = []
    for u in us:
        k = max(1, round(u[4] / (QUOTA / 2)))
        if k == 1:
            out.append(u)
        else:
            for i in range(k):
                out.append((u[0], (u[1][0], f"{u[1][1]}#{i + 1}"), 0, 0, u[4] / k, {p: v / k for p, v in u[5].items()}))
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


def voter_groups(parties, types=TYPES):
    return prefs().groups(parties, parties, types, OTHER_POS, BALANCED)


def pairwise_winner(cands, groups, weight):
    Pw = {(a, b): 0.0 for a in cands for b in cands if a != b}
    for src, w, order in groups:
        r = [c for c in order if c in cands]
        v = weight(src) * w
        for i, a in enumerate(r):
            for b in r[i + 1:]:
                Pw[(a, b)] += v
    for a in cands:
        if all(Pw[(a, b)] > Pw[(b, a)] for b in cands if b != a):
            return a, False, Pw
    wins = sorted(((Pw[(a, b)], a, b) for a in cands for b in cands if a != b and Pw[(a, b)] > Pw[(b, a)]), reverse=True)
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
    return next(c for c in cands if not any(t == c for _, t in locked)), True, Pw


def single_seats(us, types=TYPES, k=3, shift=False):
    out, by, detail = {}, {}, []
    st = {"循環": 0, "非第一偏好第一名當選": 0, "第一偏好過半": 0}
    dom = split_big([u for u in us if u[0] != ABROAD])
    for reg in REGIONS:
        for part in cut([u for u in dom if u[0] == reg], SMD_N[reg], shift):
            d = {}
            for u in part:
                for p, v in u[5].items():
                    d[p] = d.get(p, 0) + v
            cands = [p for p in d if p in POS and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s, d=d: d.get(s, 0)
            finals = _finals_for({p: d[p] for p in cands}, k,
                                 lambda f, g=g, w8=w8: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 POS, withdraw=True)
            w, cyc, _ = pairwise_winner(finals, g, w8)
            out[w] = out.get(w, 0) + 1
            by.setdefault(reg, {})
            by[reg][w] = by[reg].get(w, 0) + 1
            tot = sum(d.values())
            st["循環"] += cyc
            st["非第一偏好第一名當選"] += w != max(cands, key=lambda p: d[p])
            st["第一偏好過半"] += d[w] > tot / 2
            detail.append((reg, part, w, tuple(sorted(finals))))
    return out, st, by, detail


def list_seats(us):
    agg = {}
    for u in us:
        d = agg.setdefault(u[0], {})
        for p, v in u[5].items():
            d[p] = d.get(p, 0) + v
    abroad = agg.pop(ABROAD, {})
    dom = {r: sum(agg[r].values()) for r in REGIONS}
    D = sum(dom.values())
    out = {}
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
    return out


def head_of_gov(total):
    parties = [p for p, n in total.items() if n and p in POS]
    pr = prefs()
    groups = [(p, 1.0, pr.rank(pr.pos[p], p, parties, BALANCED)) for p in parties]
    w, cyc, Pw = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    duel = {b: (round(Pw[(w, b)]), round(Pw[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=NEED):
    return prefs().coalition(total, pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[5].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    return {p: 100 * v / s for p, v in t.items()}


def scaled(us, target):
    """把逐 ТИК 地理等比縮放到 target（全國 %）。"""
    nat = national(us)
    f = {p: target.get(p, 0) / nat[p] if nat.get(p) else 0 for p in nat}
    return [(u[0], u[1], 0, 0, u[4], {p: v * f.get(p, 0) for p, v in u[5].items()}) for u in us]


# 推估屆次：以 2026 地理為基準，統一俄羅斯逐屆讓出得票（同總統制夾第 3／5／8 屆的走向）
TERMS = {3: {UR: 52, KP: 16, LD: 9, SR: 6, NP: 10, "退休者黨": 2, "其他": 5},
         5: {UR: 47, KP: 16, LD: 9, SR: 7, NP: 13, "退休者黨": 2, "其他": 6},
         8: {UR: 42, KP: 16, LD: 8, SR: 8, NP: 17, "退休者黨": 2, "其他": 7}}


def run(name, types=TYPES, k=3, shift=False):
    us = units(name) if isinstance(name, int) and name > 2000 else scaled(units(2026), TERMS[name])
    smd, st, by, detail = single_seats(us, types, k, shift)
    lst = list_seats(us)
    total = {p: smd.get(p, 0) + lst.get(p, 0) for p in set(smd) | set(lst)}
    return us, smd, lst, total, st, by, detail


def fmt(d):
    return "、".join(f"{k} {v}" for k, v in sorted(d.items(), key=lambda x: (-x[1], x[0])) if v)


def report(label, name):
    us, smd, lst, total, st, by, detail = run(name)
    w, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, w)
    print(f"\n## {label}")
    print("得票%：", "、".join(f"{k} {v:.1f}" for k, v in sorted(national(us).items(), key=lambda x: -x[1]) if v >= 0.05))
    if isinstance(name, int) and ACTUAL.get(name):
        print("實際 450：", fmt(ACTUAL[name]))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print(f"全院 300：", fmt(total))
    best = max(total[p] for p in total if p in POS)
    print(f"行政首長：{w}；循環 {cyc}；{'單獨過半' if total[w] >= NEED else '需組閣'}；最大黨 {best}")
    print("    對決：", "、".join(f"對{b} {a}:{c}" for b, (a, c) in duel.items()))
    print(f"    組閣陣營（由近到遠）：{'＋'.join(f'{p} {total[p]}' for p in seq)}＝{acc}")
    ch = max((b for b in duel), key=lambda b: duel[b][1], default=None)
    if ch:
        print(f"    建設性更新最強挑戰者：{ch} {duel[ch][1]}（需 ≥{NEED}）")
    print("    30 日預設值：", "不需要（首長過 151 排在空缺之上）" if min(a for a, _ in duel.values()) >= NEED else "可能需要")
    print("    各區單一：", "；".join(f"{r}（{SMD_N[r]}）{fmt(c)}" for r, c in by.items()))
    combos = {}
    for d in detail:
        combos["／".join(d[3])] = combos.get("／".join(d[3]), 0) + 1
    print("    決選三人：", sorted(combos.items(), key=lambda x: -x[1])[:6])


def current_rules(year):
    """現行名單部分：225 席、全國一區、5% 門檻（以有效名單票計，近似含廢票的官方分母）、最大餘數。"""
    t = national(units(year))
    ok = {p: v for p, v in t.items() if v >= 5 and p != "其他"}
    return largest_remainder(ok, 225)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("單一 180 各區：", SMD_N)
    print("複數 120 各區 M：", LIST_M)
    if "--current" in sys.argv:
        for y in (2026, 2021, 2016):
            print(y, "現行名單 225：", fmt(current_rules(y)))
        return
    if "--sweep" in sys.argv:
        for label, types in (("全部重經濟", [(1.0, 1.0, 0.5)]), ("全部重體制", [(1.0, 0.5, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            for y in (2026, 2021):
                _, smd, _, total, _, _, _ = run(y, types)
                print(f"{label} {y}：單一 {fmt(smd)}；全院 {fmt(total)}；首長 {head_of_gov(total)[0]}")
        for y in (2026, 2021):
            _, smd, _, total, _, _, _ = run(y, shift=True)
            print(f"{y} 切點平移半區：單一 {fmt(smd)}；首長 {head_of_gov(total)[0]}")
        for ur in (30, 35, 40, 45, 50):
            base = national(units(2026))
            rest = 100 - base[UR]
            t = {p: (ur if p == UR else v * (100 - ur) / rest) for p, v in base.items()}
            TERMS["_s"] = t
            _, smd, lst, total, _, _, _ = run("_s")
            w = head_of_gov(total)[0]
            print(f"統一俄羅斯 {ur}%（2026 地理）：單一 {fmt(smd)}；全院 {fmt(total)}；首長 {w}；組閣 {coalition(total, w)}")
        return
    report("2026-09 杜馬選舉（不含電子投票）", 2026)
    report("2021-09 杜馬選舉", 2021)
    report("2016-09 杜馬選舉（經典）", 2016)
    for t in (3, 5, 8):
        report(f"推估第 {t} 屆", t)


if __name__ == "__main__":
    main()
