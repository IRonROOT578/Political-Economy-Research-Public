"""烏拉圭一院議會制：得票 → 選制 → 席次 → 首長；總統（直選、形式化）。

偏好位置與選民類型是**假設**（見 12 §2），改假設就重跑，不要手改表。

    python 生態模型.py              # 2024、2019 國會重算；首長；形式總統
    python 生態模型.py --sweep      # 敏感度

得票：選舉法院 desglose de votos 逐投票所（CRV）政黨票（_build_crv.py → 資料/crv-2024.csv 7,340 所、crv-2019.csv 7,223 所；
全國各黨得票與官方一致）。黨內派系、選票合併到黨（政黨層級）。
區：複數 4 區（蒙特維多、卡內洛內斯與東部、沿河、北部與中部）。單一 78 依有效黨票分到 4 區（最大餘數），
區內依「省（相鄰順序）→ 系列 → 投票所號」連續切成票數相近的選區，可跨省界。
國會 130＝單一 78（top-3 孔多賽）＋複數 52（聖拉古、無門檻）；過半 66。
偏好：二維（經濟：左 −1 … 右 +1；文化：自由派 −1 … 保守、強硬治安 +1）。每黨選民分三型。
校準：決選（2024 廣泛陣線 52.0：國民黨 48.0；2019 廣泛陣線 49.2：國民黨 50.8）的模型對決要接近實際。
首長：全院記名排名、孔多賽，須 ≥66。總統（形式元首）：全國名單票、政黨層級、參選方層、top-3。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 總統民意 import president as _president, fmt as _pfmt  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

PARTY = {"Partido Frente Amplio": "廣泛陣線", "Partido Nacional": "國民黨", "Partido Colorado": "紅黨",
         "Partido Identidad Soberana": "主權認同黨", "Partido Cabildo Abierto": "開放議會黨",
         "Partido Independiente": "獨立黨", "Partido de la Gente": "人民黨",
         "Partido Ecologista Radical Intransigente": "激進生態黨", "Partido Asamblea Popular": "人民大會黨"}
# 2024 的位置（經濟、文化）。見 12 §2
POS = {
    "人民大會黨": (-0.95, -0.2),
    "廣泛陣線": (-0.4, -0.35),     # 校準：2024、2019 決選
    "激進生態黨": (-0.2, -0.3),
    "獨立黨": (0.05, -0.15),
    "主權認同黨": (-0.1, 0.8),     # 2024 反建制、反疫苗、主權派新黨
    "紅黨": (0.2, 0.0),
    "國民黨": (0.45, 0.3),
    "人民黨": (0.5, 0.45),
    "開放議會黨": (0.25, 0.8),     # 退役軍人領導、強硬治安
}
POS_BY_YEAR = {2019: {"開放議會黨": (0.1, 0.8),   # 2019 首次參選：經濟上較國家主義
                      "紅黨": (0.15, -0.1)}}       # 2019 紅黨主打自由派、改革派
YEAR = [2024]
TYPES = [(0.4, 1.0, 0.5), (0.3, 0.5, 1.0), (0.3, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.3, 0.0)), (0.5, (0.3, 0.3))]
BALANCED = (0.8, 0.8)
SPREAD = 0.3   # 黨內選民分散（偏好模型 5 點）；校準見 RUNOFF
REGION_OF = {"MO": "蒙特維多",
             "CA": "卡內洛內斯與東部", "MA": "卡內洛內斯與東部", "LA": "卡內洛內斯與東部", "RO": "卡內洛內斯與東部", "TT": "卡內洛內斯與東部",
             "CO": "沿河", "SJ": "沿河", "FS": "沿河", "SO": "沿河", "RN": "沿河", "PA": "沿河",
             "FD": "北部與中部", "DU": "北部與中部", "TA": "北部與中部", "CL": "北部與中部", "RV": "北部與中部", "AR": "北部與中部", "SA": "北部與中部"}
DEPT_ORDER = ["MO", "CA", "MA", "LA", "RO", "TT", "CO", "SJ", "FS", "SO", "RN", "PA", "FD", "DU", "TA", "CL", "RV", "AR", "SA"]
REGIONS = ["蒙特維多", "卡內洛內斯與東部", "沿河", "北部與中部"]
SMD_TOTAL, LIST_TOTAL, NEED = 78, 52, 66
ACTUAL = {2024: ("眾議院 99：廣泛陣線 48、國民黨 29、紅黨 17、開放議會黨 2、主權認同黨 2、獨立黨 1；參議院 30：廣泛陣線 16、國民黨 9、紅黨 5",
                 "決選：廣泛陣線 52.0：國民黨 48.0（有效票）"),
          2019: ("眾議院 99：廣泛陣線 42、國民黨 30、紅黨 13、開放議會黨 11、其他 3；參議院 30：廣泛陣線 13、國民黨 10、紅黨 4、開放議會黨 3",
                 "決選：國民黨 50.8：廣泛陣線 49.2（有效票）")}
RUNOFF = {2024: 52.0, 2019: 49.2}   # 廣泛陣線對國民黨的決選得票 %
_UNITS = {}


def P(p):
    return POS_BY_YEAR.get(YEAR[0], {}).get(p, POS[p])


def prefs():
    pos = {p: P(p) for p in POS}
    bloc = {p: ("左" if pos[p][0] < 0 else "右") for p in pos}
    return Prefs(pos, bloc, 0.0, SPREAD, {})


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


def units(year):
    """[(區, (省, 系列, 投票所), 0, 0, 有效黨票, {黨: 票})]，依省相鄰順序 → 系列 → 投票所號。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"crv-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][4:]
        out = []
        for r in rows[1:]:
            v = {}
            for c, x in zip(cols, r[4:]):
                p = PARTY.get(c, "其他")
                v[p] = v.get(p, 0) + int(x)
            out.append((REGION_OF[r[0]], (r[0], r[1], int(r[2])), 0, 0, int(r[3]), v))
        out.sort(key=lambda u: (DEPT_ORDER.index(u[1][0]), u[1][1], u[1][2]))
        _UNITS[year] = out
    return _UNITS[year]


def layout():
    v = {}
    for u in units(2024):
        v[u[0]] = v.get(u[0], 0) + u[4]
    return largest_remainder(v, SMD_TOTAL), largest_remainder(v, LIST_TOTAL)


SMD_N, LIST_M = layout()


def voter_groups(parties, types=TYPES):
    return prefs().groups(parties, parties, types, OTHER_POS, (0.8, 0.6))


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
            for s, t in locked:
                if s == u and t not in seen:
                    seen.add(t)
                    st.append(t)
        return False
    for _, a, b in wins:
        if not reach(b, a):
            locked.add((a, b))
    return next(c for c in cands if not any(t == c for _, t in locked)), True, Pw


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
    for reg in REGIONS:
        for part in cut([u for u in us if u[0] == reg], SMD_N[reg], shift):
            d = {}
            for u in part:
                for p, v in u[5].items():
                    d[p] = d.get(p, 0) + v
            cands = [p for p in d if p in POS and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s: d.get(s, 0)
            # 參選方層：相鄰政黨的共同提名、高票讓低票與退選（shared/tools/參選判定.py）
            finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 {p: P(p) for p in POS}, withdraw=True)
            w, cyc, _ = pairwise_winner(finals, g, w8)
            out[w] = out.get(w, 0) + 1
            by.setdefault(reg, {})
            by[reg][w] = by[reg].get(w, 0) + 1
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


def runoff_check(year, types=TYPES):
    """校準：全國名單票下，廣泛陣線對國民黨一對一的模型得票 %，對照實際決選。"""
    fp = {p: v for p, v in national(units(year)).items() if p in POS}
    g = voter_groups(list(fp), types)
    _, _, Pw = pairwise_winner(["廣泛陣線", "國民黨"], g, lambda s: fp.get(s, 0))
    a, b = Pw[("廣泛陣線", "國民黨")], Pw[("國民黨", "廣泛陣線")]
    return round(100 * a / (a + b), 1)


def presidential_list(year, types=TYPES):
    """總統主版：同日國會名單票、政黨層級、參選方層（共同提名、退選）、top-3。"""
    fp = {p: v for p, v in national(units(year)).items() if p in POS and v > 0}
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(P(a), P(b))) ** 0.5
    return _president(fp, lambda parties, cands: voter_groups(parties, types), dist, list(POS), withdraw=True), fp


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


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
    if "--sweep" in sys.argv:
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            cells = []
            for y in (2024, 2019):
                YEAR[0] = y
                s_, _, t_, _, _ = chamber(units(y), types)
                res, _ = presidential_list(y, types)
                cells.append(f"{fmt(s_)} ｜ 全院 {fmt(t_)} ｜ 首長 {head_of_gov(t_)[0]} ｜ 總統 {res['winner']} ｜ 決選模型 {runoff_check(y, types)}")
            print(f"| {label} | " + " | ".join(cells) + " |")
        YEAR[0] = 2024
        print(f"| 切線位移半區 | {fmt(chamber(units(2024), shift=True)[0])} |")
        nat = national(units(2024))
        for dd in (-3, 3):
            t = dict(nat)
            t["廣泛陣線"] += dd / 100
            t["國民黨"] -= dd / 100
            smd, _, total, _, _ = chamber(scale(units(2024), t))
            print(f"| 2024 廣泛陣線 {dd:+d}／國民黨 {-dd:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    for y in (2024, 2019):
        YEAR[0] = y
        print()
        print("實際：", ACTUAL[y][0], "；", ACTUAL[y][1])
        report(str(y), units(y))
        res, fp = presidential_list(y)
        print(f"總統（形式元首）（同日國會名單票 × 參選方層）：{_pfmt(res, fp)}")
        print(f"  校準：模型廣泛陣線對國民黨 {runoff_check(y)}%（實際決選 {RUNOFF[y]}%）")


if __name__ == "__main__":
    main()
