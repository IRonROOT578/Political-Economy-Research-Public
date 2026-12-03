"""拉脫維亞一院議會制：得票 → 選制 → 席次 → 行政首長。

偏好位置與選民類型是**假設**（見 12 §2），改假設就重跑，不要手改表。

    python 生態模型.py              # 2026-10、2022-10 國會重算
    python 生態模型.py --sweep      # 敏感度
    python 生態模型.py --projection # 推估第 3 屆

得票：
- 2022：中央選舉委員會（CVK）開放資料 data.gov.lv「14. Saeimas vēlēšanas sv2022」逐投票所（iecirknis）名單票
  → 資料/lv-2022.csv（_build_lv.py；1,055 個投票所，含海外）。
- 2018（經典）：data.gov.lv「13.Saeimas vēlēšanas」逐投票所 → 資料/lv-2018.csv（_build_lv2018.py；1,078 個，含海外）；
  投票所依編號對回 2022 座標。
- 2026：CVK 只公布 5 個選區的政黨得票（cvk.lv/data/rezultati/latest.json，2026-10-16 最終）；
  選區內依 2022 母黨的投票所分布推估 → 資料/lv-2026.csv（_build_lv2026.py）。**選區總數與官方一致，選區內分布是推估。**
座標：Wikidata 市鎮／直轄市中心點；同一市鎮的投票所依編號排序。
區：5 個國內區（里加、維澤梅、拉特加萊、庫爾澤梅、澤姆加萊）＋海外。區內依座標 Hilbert 序連續切單一選區。
全院 100＝單一 60（top-3 孔多賽）＋複數 40（5 國內區＋海外、聖拉古、無門檻）。
偏好：二維（地緣：親西方、對俄強硬 −1 … 親俄、對俄緩和 +1；文化：自由 −1 … 民族保守 +1）。每黨選民分三型。
行政首長：全院 100 記名排名投票，孔多賽完成法；須 ≥51。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "shared", "tools"))
from 偏好模型 import Prefs  # noqa: E402
from 參選判定 import finals_for as _finals_for  # noqa: E402

# 位置參考 CHES 2024 拉脫維亞（eu_position、對俄、galtan），見 12 §2.1
POS = {
    "JV": (-0.9, -0.2),    # 新團結（Jaunā Vienotība）
    "PRO": (-0.85, -0.8),  # 進步黨（Progresīvie）
    "AP": (-0.85, -0.4),   # 為發展／贊成！（Attīstībai/Par!；2026 Latvijas attīstībai）
    "AS": (-0.8, 0.35),    # 團結名單（Apvienotais saraksts）
    "NA": (-0.9, 0.8),     # 民族聯盟（Nacionālā apvienība）
    "ZZS": (-0.5, 0.4),    # 綠農聯盟（ZZS）
    "K": (-0.6, 0.6),      # 保守黨（Konservatīvie；2026 JKP）
    "Rep": (-0.4, 0.5),    # 共和國（2022）
    "MMN": (-0.3, 0.2),    # 我們改變規則（2026）
    "LPV": (0.4, 0.7),     # 拉脫維亞優先（Latvija pirmajā vietā，Šlesers）
    "KuK": (0.3, 0.6),     # 給每個人（Katram un katrai，Gobzems；2026 Gobzema saraksts）
    "GS": (0.3, 0.6),
    "SDPS": (0.5, 0.3),    # 和諧（Saskaņa；2026 Saskaņas Centrs）
    "S!": (0.8, 0.65),     # 為了穩定！（Stabilitātei!）
    "SV": (0.8, 0.6),      # 主權力量（Suverēnā vara）
    "LKS": (0.95, 0.6),    # 拉脫維亞俄羅斯人聯盟
}
# 計算層用當屆位置（notes/算法/選舉結果計算方式.md）：2018 年和諧黨與統一俄羅斯黨的合作協議剛結束（2017），
# 對俄立場比 2022（俄烏戰爭後切割）更親俄。只在當屆出現的黨也放這裡，不放 POS：
# 參選方層用 POS 判斷「相鄰政黨」，多放不參選的黨會改變其他屆的共同提名。
POS_BY_YEAR = {2018: {
    "SDPS": (0.6, 0.3),
    "KPV": (-0.2, 0.3),    # 誰擁有國家？（KPV LV，反建制民粹，2022 前解體）
    "LRA": (-0.6, 0.4),    # 拉脫維亞地區聯盟（2022 併入團結名單）
}}
BASE_POS = dict(POS)


def use_year(year):
    POS.clear()
    POS.update(BASE_POS)
    POS.update(POS_BY_YEAR.get(year, {}))
TYPES = [(0.5, 1.0, 0.5), (0.2, 0.5, 1.0), (0.3, 0.8, 0.8)]
OTHER_POS = [(0.5, (0.3, 0.4)), (0.5, (-0.4, 0.3))]
BALANCED = (0.8, 0.8)

REGIONS = ["里加", "維澤梅", "拉特加萊", "庫爾澤梅", "澤姆加萊"]
ABROAD = "海外"
SMD_TOTAL, LIST_TOTAL, NEED = 60, 40, 51

# 偏好引擎參數（notes/sdd/距離模型-計劃.md）：陣營、陣營加分 β、選民分散 s、政黨反感 α
BLOC = {p: ("俄語選民" if xy[0] > 0 else "拉脫維亞語選民")
        for p, xy in {**POS, **{k: v for y in POS_BY_YEAR.values() for k, v in y.items()}}.items()}
BETA, SPREAD, ALPHA = 0.0, 0.0, {}


def prefs():
    return Prefs(POS, BLOC, BETA, SPREAD, ALPHA)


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


def hilbert(x, y, n=1 << 10):
    d, t = 0, n >> 1
    while t:
        rx, ry = int(x & t > 0), int(y & t > 0)
        d += t * t * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        t >>= 1
    return d


_UNITS = {}


def units(year):
    """[(區, (市鎮, 投票所), 經度, 緯度, 有效票, {黨: 票})]，區內依 Hilbert 排序。"""
    if year not in _UNITS:
        with open(os.path.join(HERE, "資料", f"lv-{year}.csv"), encoding="utf-8") as f:
            rows = list(csv.reader(f))
        cols = rows[0][6:]
        us = [(r[0], (r[1], int(r[2])), float(r[3]), float(r[4]), int(r[5]), {c: int(v) for c, v in zip(cols, r[6:])})
              for r in rows[1:]]
        out = []
        for reg in REGIONS:
            part = [u for u in us if u[0] == reg]
            xs, ys = [u[2] * 0.56 for u in part], [u[3] for u in part]
            x0, y0 = min(xs), min(ys)
            span = max(max(xs) - x0, max(ys) - y0) or 1.0
            part.sort(key=lambda u: (hilbert(int((u[2] * 0.56 - x0) / span * 1023), int((u[3] - y0) / span * 1023)), u[1]))
            out += part
        out += [u for u in us if u[0] == ABROAD]
        _UNITS[year] = out
    return _UNITS[year]


def layout():
    """席次分配固定用 2022 有效票（實際逐投票所）：單一 60 依國內 5 區；複數海外 [1,4]，其餘 5 區。"""
    v = {}
    for u in units(2022):
        v[u[0]] = v.get(u[0], 0) + u[4]
    dom = {r: v[r] for r in REGIONS}
    smd = largest_remainder(dom, SMD_TOTAL)
    abroad = min(4, max(1, round(v[ABROAD] * LIST_TOTAL / sum(v.values()))))
    lst = largest_remainder(dom, LIST_TOTAL - abroad)
    lst[ABROAD] = abroad
    return smd, lst


SMD_N, LIST_M = layout()


def rank_from(pos, cands, wx, wy, home=None):
    return prefs().rank(pos, home, cands, (wx, wy))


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
    return next(c for c in cands if not any(t == c for _, t in locked)), True, P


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
    first_share = []
    for reg in REGIONS:
        for part in cut([u for u in us if u[0] == reg], SMD_N[reg], shift):
            d = {}
            for u in part:
                for p, v in u[5].items():
                    d[p] = d.get(p, 0) + v
            cands = [p for p in d if p in POS and d[p] > 0]
            _g = voter_groups(cands, types)
            _w = lambda s: d.get(s, 0)
            # 參選方層：新制誘因下相鄰政黨的共同提名（shared/tools/參選判定.py；notes/算法/選舉結果計算方式.md）
            finals = _finals_for({p: d[p] for p in cands}, 3, lambda f: f[0] if len(f) == 1 else pairwise_winner(f, _g, _w)[0], POS)
            w, cyc, _ = pairwise_winner(finals, _g, _w)
            out[w] = out.get(w, 0) + 1
            by.setdefault(reg, {})
            by[reg][w] = by[reg].get(w, 0) + 1
            tot = sum(d.values())
            st["循環"] += cyc
            st["非第一偏好第一名當選"] += w != finals[0]
            st["第一偏好過半"] += d[w] > tot / 2
            first_share.append(d[w] / tot)
    first_share.sort()
    st["當選者第一偏好中位數"] = round(first_share[len(first_share) // 2] * 100, 1)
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
            k = "其他" if p.startswith("其他") else p
            out[k] = out.get(k, 0) + n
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
    return {p: v / s for p, v in t.items()}


def scale(us, target):
    """target：{黨: 全國份額}；每黨在每個投票所的票 ×（目標／實際）。"""
    base = national(us)
    return [(u[0], u[1], u[2], u[3], u[4], {p: v * target.get(p, 0) / base[p] if base.get(p) else 0 for p, v in u[5].items()})
            for u in us]


def split_party(us, parent, children):
    """把 parent 的票依比例拆成 children（同一地理），用於 2023 後分裂／合流的政黨。"""
    tot = sum(children.values())
    out = []
    for u in us:
        v = dict(u[5])
        x = v.pop(parent, 0)
        for c, s in children.items():
            v[c] = v.get(c, 0) + x * s / tot
        out.append((u[0], u[1], u[2], u[3], u[4], v))
    return out


def fmt(d):
    return "、".join(f"{k} {v}" for k, v in sorted(d.items(), key=lambda x: -x[1]) if v)


def chamber(us, types=TYPES, shift=False):
    smd, st, by = single_seats(us, types, shift)
    lst = list_seats(us)
    total = {k: smd.get(k, 0) + lst.get(k, 0) for k in set(smd) | set(lst)}
    return smd, lst, total, st, by


ACTUAL = {
    2026: ("團結名單 41、拉脫維亞優先 17、主權力量 15、民族聯盟 10、進步黨 10、新團結 7（100）", "組閣：選後協商中（見 14）"),
    2022: ("新團結 26、綠農 16、團結名單 15、民族聯盟 13、穩定！11、拉脫維亞優先 9、進步黨 10（100）", "Kariņš（新團結）：新團結＋團結名單＋民族聯盟 54；2023-09 起 Siliņa：新團結＋綠農＋進步黨 52"),
    2018: ("和諧 23、KPV LV 16、新保守黨 16、為發展／贊成！13、民族聯盟 13、綠農 11、新團結 8（100）", "2019-01 Kariņš（新團結）：新團結＋KPV LV＋新保守黨＋為發展／贊成！＋民族聯盟 66（選後 3 個月、兩位組閣人失敗後）"),
}
NAMES = {2026: "2026-10", 2022: "2022-10", 2018: "2018-10（經典）"}


def projection():
    """第 3 屆（推測）：以 2026 地理；兩翼（進步黨、民族聯盟、主權力量、拉脫維亞優先）各讓出 1/8 第一偏好給居中政黨（團結名單、綠農各半）。"""
    us = units(2026)
    nat = national(us)
    t = dict(nat)
    moved = 0
    for p in ("PRO", "NA", "SV", "LPV"):
        t[p] = nat[p] * 7 / 8
        moved += nat[p] / 8
    t["AS"] += moved / 2
    t["ZZS"] += moved / 2
    return scale(us, t)


def report(label, us, year=None):
    use_year(year)
    smd, lst, total, st, by = chamber(us)
    pm, cyc, duel = head_of_gov(total)
    seq, acc = coalition(total, pm)
    print(f"## {label}")
    print("得票%：", fmt({p: round(v * 100, 1) for p, v in national(us).items()}))
    print(f"單一 {SMD_TOTAL}：", fmt(smd), st)
    print("    各區：", "；".join(f"{r}（{SMD_N[r]}）{fmt(by.get(r, {}))}" for r in REGIONS))
    print(f"複數 {LIST_TOTAL}：", fmt(lst))
    print(f"全院 {SMD_TOTAL + LIST_TOTAL}：", fmt(total), "合計", sum(total.values()))
    print(f"行政首長：{pm}；循環 {cyc}；對決 {duel}")
    print(f"組閣聯盟／多數派政府（由近到遠）：{'＋'.join(seq)}＝{acc}")
    return total


YEARS = [y for y in (2026, 2022, 2018) if os.path.exists(os.path.join(HERE, "資料", f"lv-{y}.csv"))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"單一 {SMD_TOTAL}：", SMD_N)
    print(f"複數 {LIST_TOTAL}：", LIST_M)
    if "--sweep" in sys.argv:
        for label, types in (("基準", TYPES), ("全部重地緣", [(1.0, 1.0, 0.4)]), ("全部重文化", [(1.0, 0.4, 1.0)]),
                             ("全部均衡", [(1.0, 0.8, 0.6)])):
            a = chamber(units(2026), types)
            b = chamber(units(2022), types)
            print(f"| {label} | {fmt(a[0])} | 首長 {head_of_gov(a[2])[0]} | {fmt(b[0])} | 首長 {head_of_gov(b[2])[0]} |")
        for shift in (False, True):
            print(f"| 切線{'位移半區' if shift else '基準'} | {fmt(chamber(units(2026), shift=shift)[0])} | | {fmt(chamber(units(2022), shift=shift)[0])} |")
        nat = national(units(2026))
        for d in (-6, -3, 3, 6):
            t = dict(nat)
            t["AS"] = nat["AS"] + d / 100
            t["LPV"] = nat["LPV"] - d / 100
            smd, _, total, _, _ = chamber(scale(units(2026), t))
            print(f"| 團結名單 {d:+d}／拉脫維亞優先 {-d:+d} 點 | {fmt(smd)} | {fmt(total)} | 首長 {head_of_gov(total)[0]} |")
        return
    if "--projection" in sys.argv:
        report("推估第 3 屆", projection())
        return
    for y in YEARS:
        print("\n實際：", ACTUAL[y][0], "；", ACTUAL[y][1])
        report(NAMES[y], units(y), y)


if __name__ == "__main__":
    main()
