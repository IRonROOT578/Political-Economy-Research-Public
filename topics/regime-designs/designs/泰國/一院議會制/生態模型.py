# -*- coding: utf-8 -*-
"""泰國一院議會制：得票 → 選制 → 席次 → 首長 → 組閣。

偏好位置與選民類型是**假設**（見 12 §2），改假設就重跑，不要手改表。

    python 生態模型.py                # 2026-02、2023-05、2019-03 經典
    python 生態模型.py --projection   # 推估第 3 屆
    python 生態模型.py --poll         # 2026-09 NIDA Poll（以 2026 地理縮放）
    python 生態模型.py --sweep        # 敏感度（權重、切線偏移、民意移動）

民意：
- 2026-02：pl-2026.csv（400 選區政黨名單票，Form 6/1 OCR 397 區＋ectreport69 鏡像 3 區）
- 2023-05：pl-2023.csv（400 選區政黨名單票，ectreport66.xlsx 鏡像）
- 2019-03（經典）：cons-2019.csv（350 選區單一選票，MMA 制）

區劃（400 ＝ 單一 240 ＋ 複數 160；過半 201）：
- 10 個地理相鄰複數選區（曼谷、曼谷周邊、中部與西部、東部、北部上、北部下、東北北、東北中、東北南、南部），共 77 府。
- 複數 160：依各區有效票聖拉古配席（M ∈ [12, 21]），彈性名單（Droop 25%）、聖拉古、無法定門檻；「其他」拆 5 份小名單。
- 單一 240：依各區有效票最大餘數配席（共 240 區），區內按「府相鄰順序 → 選區號」連續等票切分（含區界交界選區依有效票比例切分）；
  top-3 孔多賽＋Ranked Pairs＋參選方層（參選判定.finals_for(..., withdraw=True)）。

偏好空間（二維）：
- 軸 0（體制／改革）：進步改革・去軍政（−1.0） ↔ 傳統保守・軍王建制（+1.0）
- 軸 1（經濟／政治風格）：福利草根動員（−1.0） ↔ 市場建制與地方家族恩庇（+1.0）
- 隔離規則：POS 僅放基準年（2026）參選政黨，歷史屆次政黨僅放 YEAR_POS[year]，避免未參選黨干擾參選方層相鄰判定。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 基準年（2026-02）參選政黨座標：(體制改革 x, 福利草根/家族恩庇 y)
# 必須保持頂層 dict literal 供 座位順序.py AST 解析，且所有 x 座標互異。
POS = {
    "人民黨": (-0.90, -0.45),
    "泰建泰黨": (-0.45, -0.25),
    "民族黨": (-0.40, -0.05),
    "新民主黨": (-0.15, -0.20),
    "為泰國家黨": (-0.10, 0.15),
    "為泰黨": (0.10, -0.35),
    "自由合泰黨": (0.15, 0.10),
    "泰團結力量黨": (0.20, 0.30),
    "新黨": (0.25, 0.20),
    "經濟黨": (0.30, -0.10),
    "合心泰黨": (0.40, 0.55),
    "民主黨": (0.45, 0.35),
    "自豪泰黨": (0.55, 0.65),
    "敢行黨": (0.60, 0.85),
    "公民力量黨": (0.80, 0.55),
    "團結建國黨": (0.90, 0.45),
}

# 計算層依屆次使用當屆座標與當屆實際參選政黨表（不將他屆限定黨混入 2026 共用 POS）
YEAR_POS = {
    2026: dict(POS),
    2023: {
        "前進黨": (-0.90, -0.45),
        "公正黨": (-0.75, -0.35),
        "泰建泰黨": (-0.45, -0.25),
        "民族黨": (-0.40, -0.05),
        "為泰黨": (-0.35, -0.55),
        "自由合泰黨": (-0.20, 0.05),
        "新民主黨": (-0.15, -0.20),
        "新黨": (0.25, 0.20),
        "泰國家發展黨": (0.30, 0.60),
        "國家發展勇敢黨": (0.40, 0.30),
        "自豪泰黨": (0.48, 0.65),
        "民主黨": (0.52, 0.40),
        "公民力量黨": (0.80, 0.55),
        "團結建國黨": (0.90, 0.45),
    },
    2019: {
        "未來前進黨": (-0.90, -0.45),
        "為國黨": (-0.65, -0.55),
        "為泰黨": (-0.55, -0.60),
        "民族黨": (-0.40, -0.05),
        "自由合泰黨": (-0.25, 0.00),
        "新經濟黨": (-0.12, -0.15),
        "自豪泰黨": (0.30, 0.65),
        "泰國家發展黨": (0.32, 0.60),
        "國家發展黨": (0.34, 0.45),
        "民主黨": (0.38, 0.35),
        "公民力量黨": (0.85, 0.45),
        "合泰之力黨": (0.92, 0.30),
    },
}

YEAR = [2026]
TYPES = [(0.45, 1.0, 0.45), (0.25, 0.45, 1.0), (0.30, 0.80, 0.80)]
OTHER_POS = [(0.5, (-0.10, 0.10)), (0.5, (0.35, 0.45))]
BALANCED = (0.80, 0.80)
SPREAD = 0.25

REGIONS = ["曼谷", "曼谷周邊", "中部與西部", "東部", "北部上", "北部下", "東北北", "東北中", "東北南", "南部"]
SMD_TOTAL, LIST_TOTAL, NEED = 240, 160, 201
_UNITS = {}


def cur_pos():
    return YEAR_POS[YEAR[0]]


def P(p):
    return cur_pos()[p]


def prefs():
    pos = cur_pos()
    bloc = {p: ("改革" if pos[p][0] < 0 else "保守") for p in pos}
    return Prefs(pos, bloc, 0.0, SPREAD, {})


def largest_remainder(weights, seats):
    tot = sum(weights.values())
    q = {k: v * seats / tot for k, v in weights.items()}
    got = {k: int(v) for k, v in q.items()}
    for k in sorted(q, key=lambda x: (-(q[x] - int(q[x])), x))[:seats - sum(got.values())]:
        got[k] += 1
    return got


def sainte_lague(weights, seats):
    got = {k: 0 for k in weights}
    keys = sorted(k for k, w in weights.items() if w > 0)
    for _ in range(seats):
        k = max(keys, key=lambda x: (weights[x] / (2 * got[x] + 1), -keys.index(x)))
        got[k] += 1
    return got


def units(year):
    """[(區, (省碼, 選區號), 0, 0, 有效票, {黨: 票})]，檔案已依地理相鄰序排列。"""
    if year not in _UNITS:
        fname = f"cons-{year}.csv" if year == 2019 else f"pl-{year}.csv"
        with open(os.path.join(HERE, "資料", fname), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][5:]
        out = []
        for r in rows[1:]:
            v = {c: int(x) for c, x in zip(cols, r[5:])}
            out.append((r[0], (r[1], int(r[3])), 0, 0, int(r[4]), v))
        _UNITS[year] = out
    return _UNITS[year]


def layout():
    v = {}
    for u in units(2026):
        v[u[0]] = v.get(u[0], 0) + u[4]
    return largest_remainder(v, SMD_TOTAL), sainte_lague(v, LIST_TOTAL)


SMD_N, LIST_M = layout()


def voter_groups(parties, types=TYPES):
    return prefs().groups(parties, parties, types, OTHER_POS, (0.80, 0.80))


def pairwise_winner(cands, groups, weight):
    cands = sorted(cands)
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
    wins = sorted(((Pw[(a, b)], a, b) for a in cands for b in cands if a != b and Pw[(a, b)] > Pw[(b, a)]),
                  key=lambda x: (-x[0], x[1], x[2]))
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
    tops = [c for c in cands if not any(t == c for _, t in locked)]
    # 確定性平手決勝（依總權重較高者，再依名稱）
    w = max(tops, key=lambda c: (weight(c), c))
    return w, True, Pw


def cut(rows, n, shift=False):
    """將相鄰選區依等有效票區間（含交界按比例切分）精確切分為 n 個等票單一選區。"""
    tot = sum(u[4] for u in rows)
    target = tot / n
    cum = []
    acc = 0.0
    for u in rows:
        cum.append((acc, acc + u[4], u))
        acc += u[4]
    if shift and n > 1:
        offset = target / 2
    else:
        offset = 0.0
    out = []
    for k in range(n):
        lo = k * target + offset
        hi = (k + 1) * target + offset
        d = {}
        # 對區間 [lo, hi]（模 tot 環繞）累積各黨票數
        segs = [(lo, min(hi, tot))]
        if hi > tot:
            segs.append((0.0, hi - tot))
        for a, b in segs:
            for u0, u1, u in cum:
                ov = min(b, u1) - max(a, u0)
                if ov > 1e-9:
                    frac = ov / (u1 - u0)
                    for p, v in u[5].items():
                        d[p] = d.get(p, 0.0) + v * frac
        out.append(d)
    assert len(out) == n
    return out


def single_seats(us, types=TYPES, shift=False):
    out, by = {}, {}
    st = {"循環": 0, "非第一偏好第一名當選": 0, "第一偏好過半": 0}
    pos = cur_pos()
    for reg in REGIONS:
        for d in cut([u for u in us if u[0] == reg], SMD_N[reg], shift):
            cands = sorted(p for p in d if p in pos and d[p] > 0)
            g = voter_groups(cands, types)
            w8 = lambda s, _d=d: _d.get(s, 0.0)
            finals = _finals_for({p: d[p] for p in cands}, 3,
                                 lambda f, _g=g, _w=w8: f[0] if len(f) == 1 else pairwise_winner(f, _g, _w)[0],
                                 pos, withdraw=True)
            w, cyc, _ = pairwise_winner(finals, g, w8)
            out[w] = out.get(w, 0) + 1
            by.setdefault(reg, {})
            by[reg][w] = by[reg].get(w, 0) + 1
            st["循環"] += cyc
            st["非第一偏好第一名當選"] += int(w != max(cands, key=lambda p: (d[p], p)))
            st["第一偏好過半"] += int(d[w] > sum(d.values()) / 2)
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
            d[f"其他{i}"] = o / 5
        for p, n in sainte_lague(d, m).items():
            key = "其他" if p.startswith("其他") else p
            out[key] = out.get(key, 0) + n
    return out


def chamber(us, types=TYPES, shift=False):
    smd, st, by = single_seats(us, types, shift)
    lst = list_seats(us)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, by


def head_of_gov(total):
    pos = cur_pos()
    parties = sorted(p for p, n in total.items() if n and p in pos)
    pr = prefs()
    groups = [(p, 1.0, pr.rank(pr.pos[p], p, parties, BALANCED)) for p in parties]
    w, cyc, Pw = pairwise_winner(parties, groups, lambda s: total.get(s, 0))
    duel = {b: (round(Pw[(w, b)]), round(Pw[(b, w)])) for b in parties if b != w}
    return w, cyc, duel


def coalition(total, pm, need=NEED):
    pos = cur_pos()
    return prefs().coalition({p: n for p, n in total.items() if p in pos}, pm, need, BALANCED)


def national(us):
    t = {}
    for u in us:
        for p, v in u[5].items():
            t[p] = t.get(p, 0) + v
    s = sum(t.values())
    return {p: v / s for p, v in t.items()}


def scale(us, target):
    base = national(us)
    out = []
    for u in us:
        nv = {p: v * target.get(p, 0) / base[p] if base.get(p) else 0 for p, v in u[5].items()}
        out.append((u[0], u[1], u[2], u[3], sum(nv.values()), nv))
    return out


def poll_targets():
    """2026-09 NIDA Poll（9/18–23 調查，9/27 公布）全國意向，其餘依 2026 基準比例分配。"""
    nat = national(units(2026))
    known = {"人民黨": 0.3540, "為泰黨": 0.1844, "自豪泰黨": 0.1208, "民主黨": 0.0980}
    rem = 1.0 - sum(known.values())
    other_base = sum(v for k, v in nat.items() if k not in known)
    t = {k: (known[k] if k in known else v / other_base * rem) for k, v in nat.items()}
    return t


def projection_units():
    """第 3 屆假設：以 2026 地理為底，廢除官派省長與改彈性名單削弱家族動員約 4 個百分點（自豪泰 −2%、敢行 −2%），重分給為泰＋2%、人民黨＋2%。"""
    t = dict(national(units(2026)))
    t["自豪泰黨"] -= 0.02
    t["敢行黨"] -= 0.02
    t["為泰黨"] += 0.02
    t["人民黨"] += 0.02
    return scale(units(2026), t)


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}"
                    for k, v in sorted(d.items(), key=lambda x: (-x[1], x[0])) if v)


def report(label, us):
    smd, lst, total, st, by = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{r}（{SMD_N[r]}）{fmt(by.get(r, {}))}" for r in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟（由近到遠）：{'＋'.join(seq)}＝{acc}")
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--projection" in sys.argv:
        YEAR[0] = 2026
        print()
        report("推估第 3 屆", projection_units())
        return
    if "--poll" in sys.argv:
        YEAR[0] = 2026
        print()
        report("2026-09 民調 NIDA", scale(units(2026), poll_targets()))
        return
    if "--sweep" in sys.argv:
        YEAR[0] = 2026
        us = units(2026)
        print("\n=== 2026-02 敏感度 ===")
        for label, types in (("基準", TYPES),
                             ("全部重體制", [(1.0, 1.0, 0.45)]),
                             ("全部重風格", [(1.0, 0.45, 1.0)]),
                             ("全部均衡", [(1.0, 0.80, 0.80)])):
            s_, _, t_, _, _ = chamber(us, types)
            pm, _, _ = head_of_gov(t_)
            print(f"| {label} | 單一 {fmt(s_)} | 全院 {fmt(t_)} | 首長 {pm} |")
        s_sh, _, t_sh, _, _ = chamber(us, TYPES, shift=True)
        print(f"| 切線位移半區 | 單一 {fmt(s_sh)} | 全院 {fmt(t_sh)} | 首長 {head_of_gov(t_sh)[0]} |")
        nat = national(us)
        for party, dd in (("為泰黨", -3), ("為泰黨", 3), ("人民黨", 4)):
            t = dict(nat)
            t[party] += dd / 100
            t["自豪泰黨"] -= dd / 100
            s_, _, tot, _, _ = chamber(scale(us, t))
            print(f"| {party} {dd:+d}／自豪泰 {-dd:+d} 點 | 單一 {fmt(s_)} | 全院 {fmt(tot)} | 首長 {head_of_gov(tot)[0]} |")
        return

    for y, label in ((2026, "2026-02"), (2023, "2023-05"), (2019, "2019-03 經典")):
        YEAR[0] = y
        print()
        report(label, units(y))
    YEAR[0] = 2026


if __name__ == "__main__":
    main()
