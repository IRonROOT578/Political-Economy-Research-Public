"""哥倫比亞一院議會制：得票 → 選制 → 席次 → 首長；總統（直選、形式化）。

偏好位置與選民類型是**假設**（見 12 §2），改假設就重跑，不要手改表。

    python 生態模型.py              # 2026-03 國會重算；首長；形式總統
    python 生態模型.py --sweep      # 敏感度
    python 生態模型.py --classic    # 另算 2018（經典：datos.gov.co 逐桌 → _build_datos2018.py → 資料/sen-2018.csv）

得票：國家戶政登記處逐桌（MMV）最終計票，參議院全國選區名單票，加總到投票站（_build_mmv.py → 資料/sen-2026.csv，
14,430 個投票站；全國各黨得票與全國選委會最終結果一致）。現行參議院是全國一區比例名單，名單票直接當第一偏好。
區：複數 6 區（加勒比、安蒂奧基亞與咖啡區、波哥大與海外、東部、太平洋、南部與亞馬遜）。單一 176 依有效黨票分到 6 區，
區內依「省（相鄰順序）→ 市鎮 → 區 → 投票站」連續切成票數相近的選區，可跨省界。海外票沒有國內登記地，併入波哥大與海外區。
國會 300＝單一 176（top-3 孔多賽）＋複數 120（聖拉古、無門檻）＋族群 4（原住民 2、非洲裔 2，固定列出）；過半 151。
偏好：二維（經濟：左 −1 … 右 +1；安全與和平：談判和平 −1 … 強硬治安 +1）。每黨選民分三型。
校準：2026 總統決選（歷史公約 49.5：右派 50.5，政黨層級）的模型對決（歷史公約對民主中心）要接近實際。
首長：全院記名排名、孔多賽，須 ≥151。總統（形式元首）：全國名單票、政黨層級、參選方層、top-3。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 總統民意 import president as _president, fmt as _pfmt  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

PARTY = {"PACTO HISTÓRICO SENADO": "歷史公約", "PARTIDO CENTRO DEMOCRÁTICO": "民主中心", "PARTIDO LIBERAL COLOMBIANO": "自由黨",
         "ALIANZA POR COLOMBIA": "哥倫比亞聯盟", "PARTIDO CONSERVADOR COLOMBIANO": "保守黨",
         "PARTIDO DE LA UNIÓN POR LA GENTE - PARTIDO DE LA U": "國家團結黨", "COALICIÓN CAMBIO RADICAL - ALMA": "激進變革",
         "AHORA COLOMBIA": "現在哥倫比亞", "MOVIMIENTO SALVACIÓN NACIONAL": "國家救贖", "FRENTE AMPLIO UNITARIO": "廣泛統一陣線",
         "CREEMOS": "我們相信", "COALICIÓN FUERZA CIUDADANA": "公民力量",
         # 2018 名單
         "PARTIDO CAMBIO RADICAL": "激進變革", "PARTIDO SOCIAL DE UNIDAD NACIONAL PARTIDO DE LA U": "國家團結黨",
         "PARTIDO ALIANZA VERDE": "綠色聯盟", "PARTIDO POLO DEMOCRÁTICO ALTERNATIVO": "民主極",
         "COALICIÓN LISTA DE LA DECENCIA (ASI,UP,MAIS)": "正派名單", "PARTIDO POLÍTICO MIRA": "MIRA",
         "G.S.C. COLOMBIA JUSTA LIBRES": "正義自由哥倫比亞", "PARTIDO OPCIÓN CIUDADANA": "公民選擇",
         "PARTIDO FUERZA ALTERNATIVA REVOLUCIONARIA DEL COMÚ": "共同力量"}
# 2026 的位置（經濟、安全與和平）。見 12 §2
POS = {
    "歷史公約": (-0.55, -0.5),       # 校準：2026 總統決選
    "廣泛統一陣線": (-0.65, -0.6),
    "公民力量": (-0.5, -0.4),
    "哥倫比亞聯盟": (-0.3, -0.35),   # 綠色聯盟、En Marcha、ASI 等的聯合名單
    "現在哥倫比亞": (0.05, 0.0),      # Dignidad y Compromiso、新自由主義、MIRA
    "自由黨": (0.05, 0.1),
    "國家團結黨": (0.25, 0.3),
    "激進變革": (0.45, 0.5),
    "保守黨": (0.5, 0.6),
    "我們相信": (0.5, 0.65),
    "民主中心": (0.65, 0.85),
    "國家救贖": (0.65, 0.9),
}
# 計算層：2018 年和平協議剛簽（2016），自由黨、國家團結黨（時任執政黨）偏談判和平
# 民主中心 2018 年主打反對和平協議；正派名單、民主中心以 2018 總統決選校準（模型 43.7，實際 43.6）
# 2018 才有的名單只放這裡、不放 POS：參選方層用整張位置表判斷「相鄰政黨」，多放不參選的黨會改變 2026 的共同提名。
POS_BY_YEAR = {2018: {"自由黨": (0.0, -0.1), "國家團結黨": (0.15, 0.0), "民主中心": (0.8, 1.0),
    "共同力量": (-0.95, -0.9),        # 前游擊隊組成的政黨
    "民主極": (-0.6, -0.55),
    "正派名單": (-0.45, -0.45),        # 歷史公約前身（2018 總統決選左派候選人的聯合名單）
    "綠色聯盟": (-0.25, -0.4),
    "MIRA": (0.2, 0.5),
    "公民選擇": (0.3, 0.4),
    "正義自由哥倫比亞": (0.4, 0.8),   # 基督教保守派
}}
YEAR = [2026]
TYPES = [(0.4, 1.0, 0.5), (0.3, 0.5, 1.0), (0.3, 0.8, 0.8)]
OTHER_POS = [(0.5, (-0.2, -0.1)), (0.5, (0.3, 0.3))]
BALANCED = (0.8, 0.8)
SPREAD = 0.3   # 黨內選民分散（偏好模型 5 點）
REGION_OF = {}
for reg, ds in (("加勒比", "03 05 12 13 48 21 28 56"), ("安蒂奧基亞與咖啡區", "01 09 24 26"), ("波哥大與海外", "16 88"),
                ("東部", "15 07 27 25 40 46 52 72"), ("太平洋", "17 31"), ("南部與亞馬遜", "11 23 19 29 44 64 60 50 54 68")):
    for d in ds.split():
        REGION_OF[d] = reg
DEPT_ORDER = "48 12 21 03 05 28 13 56 01 09 24 26 16 88 15 07 27 25 40 46 72 52 17 31 11 23 29 19 44 64 54 50 68 60".split()
REGIONS = ["加勒比", "安蒂奧基亞與咖啡區", "波哥大與海外", "東部", "太平洋", "南部與亞馬遜"]
SMD_TOTAL, LIST_TOTAL, NEED = 176, 120, 151
ETHNIC = {"原住民代表": 2, "非洲裔代表": 2}
ACTUAL = {2018: ("參議院全國 100（＋和平協議 5、原住民 2、反對派席 1）：民主中心 19、激進變革 16、保守黨 14、自由黨 14、MIRA 3、正義自由哥倫比亞 3 等（各報導對其他黨數字不一）",
                 "總統決選：右派（民主中心）56.4：左派 43.6（兩候選人之間）"),
          2026: ("參議院全國 100＋反對派席 1：歷史公約 26、民主中心 17、自由黨 13、哥倫比亞聯盟 11、保守黨 10、國家團結黨 8、激進變革 7、現在哥倫比亞 5、國家救贖 4；原住民 2",
                 "總統決選：右派（Defensores de la Patria）50.5：歷史公約 49.5（政黨層級）")}
RUNOFF = {2026: 49.5, 2018: 43.6}   # 左派對右派的總統決選得票 %（政黨層級）
LEFT = {2026: "歷史公約", 2018: "正派名單"}
_UNITS = {}


def cur_pos():
    return {**POS, **POS_BY_YEAR.get(YEAR[0], {})}


def P(p):
    return cur_pos()[p]


def prefs():
    pos = {p: P(p) for p in cur_pos()}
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
    """[(區, (省, 市鎮, 區, 投票站), 0, 0, 有效黨票, {黨: 票})]，依省相鄰順序 → 市鎮 → 區 → 投票站。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"sen-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][7:]
        out = []
        for r in rows[1:]:
            v = {}
            for c, x in zip(cols, r[7:]):
                p = PARTY.get(c, "其他")
                v[p] = v.get(p, 0) + int(x)
            out.append((REGION_OF[r[0]], (r[0], r[1], r[2], r[3]), 0, 0, int(r[6]), v))
        out.sort(key=lambda u: (DEPT_ORDER.index(u[1][0]), u[1][1], u[1][2], u[1][3]))
        _UNITS[year] = out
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
            cands = [p for p in d if p in cur_pos() and d[p] > 0]
            g = voter_groups(cands, types)
            w8 = lambda s: d.get(s, 0)
            # 參選方層：相鄰政黨的共同提名、高票讓低票與退選（shared/tools/參選判定.py）
            finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, g, w8)[0],
                                 {p: P(p) for p in cur_pos()}, withdraw=True)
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
    total.update(ETHNIC)
    return smd, lst, total, st, by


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


def runoff_check(year, types=TYPES):
    """校準：全國名單票下，歷史公約對民主中心一對一的模型得票 %，對照實際決選（歷史公約對右派）。"""
    fp = {p: v for p, v in national(units(year)).items() if p in cur_pos()}
    g = voter_groups(list(fp), types)
    L = LEFT[year]
    _, _, Pw = pairwise_winner([L, "民主中心"], g, lambda s: fp.get(s, 0))
    a, b = Pw[(L, "民主中心")], Pw[("民主中心", L)]
    return round(100 * a / (a + b), 1)


def presidential_list(year, types=TYPES):
    """總統主版：同日國會名單票、政黨層級、參選方層（共同提名、退選）、top-3。"""
    fp = {p: v for p, v in national(units(year)).items() if p in cur_pos() and v > 0}
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(P(a), P(b))) ** 0.5
    return _president(fp, lambda parties, cands: voter_groups(parties, types), dist, list(cur_pos()), withdraw=True), fp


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
    print(f"族群 4：", fmt(ETHNIC))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL + 4}：", fmt(total), "合計", sum(total.values()))
    print(f"首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟（由近到遠）：{'＋'.join(seq)}＝{acc}")
    return total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    us = units(2026)
    if "--sweep" in sys.argv:
        for label, types in (("基準", TYPES), ("全部重經濟", [(1.0, 1.0, 0.4)]), ("全部重安全", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.8)])):
            s_, _, t_, _, _ = chamber(us, types)
            res, _ = presidential_list(2026, types)
            print(f"| {label} | {fmt(s_)} | {fmt(t_)} | 首長 {head_of_gov(t_)[0]} | 總統 {res['winner']} | 決選模型 {runoff_check(2026, types)} |")
        print(f"| 切線位移半區 | {fmt(chamber(us, shift=True)[0])} |")
        nat = national(us)
        for dd in (-4, 4):
            t = dict(nat)
            t["歷史公約"] += dd / 100
            t["民主中心"] -= dd / 100
            smd, _, total, _, _ = chamber(scale(us, t))
            print(f"| 歷史公約 {dd:+d}／民主中心 {-dd:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    print()
    print("實際：", ACTUAL[2026][0], "；", ACTUAL[2026][1])
    report("2026-03", us)
    res, fp = presidential_list(2026)
    print(f"總統（形式元首）（同日國會名單票 × 參選方層）：{_pfmt(res, fp)}")
    print(f"  校準：模型歷史公約對民主中心 {runoff_check(2026)}%（實際決選歷史公約對右派 {RUNOFF[2026]}%）")
    if "--classic" in sys.argv:
        YEAR[0] = 2018
        print()
        print("實際：", ACTUAL[2018][0], "；", ACTUAL[2018][1])
        report("2018-03（經典：兩極決選）", units(2018))
        res, fp = presidential_list(2018)
        print(f"總統（形式元首）（同日國會名單票 × 參選方層）：{_pfmt(res, fp)}")
        print(f"  校準：模型正派名單對民主中心 {runoff_check(2018)}%（實際決選左派對右派 {RUNOFF[2018]}%）")
        YEAR[0] = 2026


if __name__ == "__main__":
    main()
