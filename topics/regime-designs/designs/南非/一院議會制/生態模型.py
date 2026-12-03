"""南非一院議會制：得票 → 選制 → 席次 → 總統（國會選出的行政首長）。

偏好位置與選民類型是**假設**（見 12 §2），改假設就重跑，不要手改表。

    python 生態模型.py              # 2024、2019、2014、2009 國會重算；總統（首長）；組閣
    python 生態模型.py --sweep      # 敏感度

得票：選舉委員會（IEC）全國選舉逐投票區（VD）結果（2024 23,292 區、2019 23,050 區、2014 21,997 區、2009 19,537 區）；
2024 用全國（補償）名單票。全國各黨得票與官方一致（2024 非國大 6,459,692、2019 非國大 10,026,475）。
單一 240：依各省有效票分配（最大餘數；海外票併入豪登），省內依「市 → 投票區號」連續切成票數相近的選區。
複數 160：6 區（豪登北、豪登南、夸祖魯－納塔爾、西開普與北開普、東開普與自由邦、北部），聖拉古、無門檻。
國會 400＝單一 240（top-3 孔多賽）＋複數 160；過半 201。
偏好：二維（經濟：國家主導、再分配 −1 … 市場 +1；第二軸：自由派、不分種族、憲政 −1 … 民族主義、傳統、民粹 +1）。每黨選民分三型。
檢查：以現實國會席次跑首長選舉，2024 應得非國大、並由非國大與民主聯盟等組多數（2024 國會選總統 283：44）。
總統（行政首長）：全院記名排名、孔多賽，須 ≥201。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

PARTY = {"AFRICAN NATIONAL CONGRESS": "非國大", "DEMOCRATIC ALLIANCE": "民主聯盟", "UMKHONTO WESIZWE": "民族之矛",
         "ECONOMIC FREEDOM FIGHTERS": "經濟自由鬥士", "INKATHA FREEDOM PARTY": "因卡塔", "PATRIOTIC ALLIANCE": "愛國聯盟",
         "VRYHEIDSFRONT PLUS": "自由陣線", "ACTIONSA": "行動南非", "AFRICAN CHRISTIAN DEMOCRATIC PARTY": "基督教民主黨",
         "UNITED DEMOCRATIC MOVEMENT": "聯合民主運動", "RISE MZANSI": "崛起南非",
         "BUILD ONE SOUTH AFRICA WITH MMUSI MAIMANE": "建設一個南非", "AFRICAN TRANSFORMATION MOVEMENT": "非洲轉型運動",
         "AL JAMA-AH": "賈瑪阿", "PAN AFRICANIST CONGRESS OF AZANIA": "泛非大會", "GOOD": "GOOD",
         "NATIONAL FREEDOM PARTY": "國家自由黨", "AFRICAN INDEPENDENT CONGRESS": "非洲獨立大會",
         "CONGRESS  OF THE PEOPLE": "人民大會黨", "CONGRESS OF THE PEOPLE": "人民大會黨",
         "AGANG SOUTH AFRICA": "阿甘南非", "INDEPENDENT DEMOCRATS": "獨立民主黨",
         "UNITED CHRISTIAN DEMOCRATIC PARTY": "聯合基督教民主黨", "MINORITY FRONT": "少數陣線",
         "AZANIAN PEOPLE'S ORGANISATION": "阿扎尼亞人民組織", "AFRICAN PEOPLE'S CONVENTION": "非洲人民大會"}
# 2024 的位置（經濟、第二軸）。見 12 §2
POS = {
    "經濟自由鬥士": (-0.9, 0.55),
    "民族之矛": (-0.7, 0.8),       # 2023 年底成立，主張修改憲法、恢復傳統權威
    "阿扎尼亞人民組織": (-0.75, 0.55),
    "泛非大會": (-0.7, 0.6),
    "非洲人民大會": (-0.6, 0.4),
    "非洲轉型運動": (-0.4, 0.6),
    "非國大": (-0.35, 0.0),
    "非洲獨立大會": (-0.3, 0.3),
    "GOOD": (-0.3, -0.3),
    "賈瑪阿": (-0.2, 0.5),
    "聯合民主運動": (-0.2, -0.1),
    "少數陣線": (-0.15, 0.1),
    "崛起南非": (-0.1, -0.4),
    "國家自由黨": (-0.1, 0.4),
    "人民大會黨": (0.0, -0.3),
    "愛國聯盟": (0.0, 0.5),
    "獨立民主黨": (0.05, -0.5),
    "因卡塔": (0.1, 0.6),
    "聯合基督教民主黨": (0.15, 0.45),
    "阿甘南非": (0.2, -0.55),
    "基督教民主黨": (0.3, 0.75),
    "建設一個南非": (0.4, -0.2),
    "行動南非": (0.4, 0.4),
    "民主聯盟": (0.6, -0.5),
    "自由陣線": (0.6, 0.6),
}
POS_BY_YEAR = {
    2014: {
        "非國大": (-0.35, 0.15),     # 祖馬第二任，傳統／民粹側仍在黨內
        "民主聯盟": (0.55, -0.55),   # 齊勒時期偏向憲政與市場中間偏右
        "國家自由黨": (0.0, 0.5),
    },
    2009: {
        "非國大": (-0.4, 0.15),      # 2007 波羅克瓦內後祖馬首任＋左翼聯盟
        "人民大會黨": (-0.05, -0.35),  # 姆貝基派分家，偏憲政與溫和市場
        "民主聯盟": (0.55, -0.55),
    },
}
YEAR = [2024]
TYPES = [(0.4, 1.0, 0.5), (0.3, 0.5, 1.0), (0.3, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.3, 0.3)), (0.5, (0.2, 0.2))]
BALANCED = (0.8, 0.8)
SPREAD = 0.3   # 黨內選民分散（偏好模型 5 點）
GP_NORTH = ("TSH", "EKU", "GT423", "GT461", "GT462")   # 茨瓦內（含 2009 GT461/GT462）、埃庫爾胡萊尼、萊塞迪
PROV_CN = {"Gauteng": "豪登", "KwaZulu-Natal": "夸祖魯－納塔爾", "Western Cape": "西開普", "Eastern Cape": "東開普",
           "Limpopo": "林波波", "Mpumalanga": "姆普馬蘭加", "North West": "西北", "Free State": "自由邦", "Northern Cape": "北開普"}
PROV_ORDER = ["Gauteng", "Mpumalanga", "Limpopo", "North West", "Free State", "Northern Cape", "Western Cape", "Eastern Cape",
              "KwaZulu-Natal"]
REGIONS = ["豪登北", "豪登南", "夸祖魯－納塔爾", "西開普與北開普", "東開普與自由邦", "北部"]
SMD_TOTAL, LIST_TOTAL, NEED = 240, 160, 201
ACTUAL = {2024: {"非國大": 159, "民主聯盟": 87, "民族之矛": 58, "經濟自由鬥士": 39, "因卡塔": 17, "愛國聯盟": 9, "自由陣線": 6,
                 "行動南非": 6, "基督教民主黨": 3, "聯合民主運動": 3, "崛起南非": 2, "建設一個南非": 2, "非洲轉型運動": 2,
                 "賈瑪阿": 2, "泛非大會": 1, "GOOD": 1, "其他": 3},
          2019: {"非國大": 230, "民主聯盟": 84, "經濟自由鬥士": 44, "因卡塔": 14, "自由陣線": 10, "基督教民主黨": 4,
                 "聯合民主運動": 2, "非洲轉型運動": 2, "GOOD": 2, "國家自由黨": 2, "非洲獨立大會": 2, "人民大會黨": 2,
                 "泛非大會": 1, "賈瑪阿": 1},
          2014: {"非國大": 249, "民主聯盟": 89, "經濟自由鬥士": 25, "因卡塔": 10, "國家自由黨": 6, "聯合民主運動": 4,
                 "自由陣線": 4, "人民大會黨": 3, "基督教民主黨": 3, "非洲獨立大會": 3, "阿甘南非": 2, "泛非大會": 1,
                 "非洲人民大會": 1},
          2009: {"非國大": 264, "民主聯盟": 67, "人民大會黨": 30, "因卡塔": 18, "獨立民主黨": 4, "聯合民主運動": 4,
                 "自由陣線": 4, "基督教民主黨": 3, "聯合基督教民主黨": 2, "泛非大會": 1, "少數陣線": 1,
                 "阿扎尼亞人民組織": 1, "非洲人民大會": 1}}
_UNITS = {}


def region_of(prov, muni):
    if prov.startswith("Out of Country"):
        return "豪登北"
    if prov == "Gauteng":
        return "豪登北" if muni.split(" ")[0] in GP_NORTH else "豪登南"
    return {"KwaZulu-Natal": "夸祖魯－納塔爾", "Western Cape": "西開普與北開普", "Northern Cape": "西開普與北開普",
            "Eastern Cape": "東開普與自由邦", "Free State": "東開普與自由邦"}.get(prov, "北部")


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
    """[(複數區, (省, 市, 投票區), 0, 0, 有效票, {黨: 票})]，依省 → 市 → 投票區號；海外票併入豪登。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"vd-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][4:]
        out = []
        for r in rows[1:]:
            v = {}
            for c, x in zip(cols, r[4:]):
                p = PARTY.get(c, "其他")
                v[p] = v.get(p, 0) + int(x)
            prov = "Gauteng" if r[0].startswith("Out of Country") else r[0]
            out.append((region_of(r[0], r[1]), (prov, r[1], r[2]), 0, 0, int(r[3]), v))
        out.sort(key=lambda u: (PROV_ORDER.index(u[1][0]), u[1][1], u[1][2]))
        _UNITS[year] = out
    return _UNITS[year]


def layout():
    v, p = {}, {}
    for u in units(2024):
        v[u[0]] = v.get(u[0], 0) + u[4]
        p[u[1][0]] = p.get(u[1][0], 0) + u[4]
    return largest_remainder(p, SMD_TOTAL), largest_remainder(v, LIST_TOTAL)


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
    for prov in PROV_ORDER:
        for part in cut([u for u in us if u[1][0] == prov], SMD_N[prov], shift):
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
            by.setdefault(prov, {})
            by[prov][w] = by[prov].get(w, 0) + 1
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


def fmt(d):
    return "、".join(f"{k} {round(v) if isinstance(v, float) else v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def report(label, us):
    smd, lst, total, st, by = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各省：", "；".join(f"{PROV_CN[r]}（{SMD_N[r]}）{fmt(by.get(r, {}))}" for r in PROV_ORDER))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"總統（首長）：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟（由近到遠）：{'＋'.join(seq)}＝{acc}")
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", {PROV_CN[k]: v for k, v in SMD_N.items()})
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重第二軸", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            cells = []
            for y in (2024, 2019, 2014, 2009):
                YEAR[0] = y
                s_, _, t_, _, _ = chamber(units(y), types)
                cells.append(f"{fmt(s_)} ｜ 全院 {fmt(t_)} ｜ 首長 {head_of_gov(t_)[0]}")
            print(f"| {label} | " + " | ".join(cells) + " |")
        YEAR[0] = 2024
        print(f"| 切線位移半區 | {fmt(chamber(units(2024), shift=True)[0])} |")
        nat = national(units(2024))
        for dd in (-4, 4):
            t = dict(nat)
            t["非國大"] += dd / 100
            t["民族之矛"] -= dd / 100
            smd, _, total, _, _ = chamber(scale(units(2024), t))
            print(f"| 2024 非國大 {dd:+d}／民族之矛 {-dd:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    for y in (2024, 2019, 2014, 2009):
        YEAR[0] = y
        print()
        act = {k: v for k, v in ACTUAL[y].items() if v}
        pm, _, duel = head_of_gov(act)
        seq, acc = coalition(act, pm)
        print("現實國民議會：", fmt(act))
        print(f"  檢查（現實席次跑首長選舉）：{pm}；對決 {duel}；組閣 {'＋'.join(seq)}＝{acc}")
        report(str(y), units(y))


if __name__ == "__main__":
    main()
