"""南韓一院議會制：國會席次 → 首長（全院記名排名）→ 組閣；總統（直選、形式化）。

國會與選制和 ../一院總統制 相同（250＝單一 150 top-3 孔多賽＋複數 100 八區黑爾＋最大餘數），
席次直接呼叫 ../一院總統制/近期大選推估.py 與 民調推估.py（2024 逐邑面洞實際得票、蓋洛普民調），不另寫一份。

    python 生態模型.py

首長：全院 250 記名排名、孔多賽完成法（Ranked Pairs）；議員依所屬政黨的排序（近期大選推估.kr_orders，
與選民同一套第二偏好假設）。須在與「維持空缺」的對決中勝出；30 日內選不出，兩兩對決第一名就任。
組閣：由首長沿首長黨的主要排序往外加黨，到 ≥126。
建設性更新：挑戰者在一對一中拿到 ≥126 才換人；本檔印出最強挑戰者對現任首長的席次。
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRES = os.path.join(HERE, "..", "一院總統制")
sys.path.insert(0, PRES)
import 近期大選推估 as K  # noqa: E402
import 民調推估 as POLL  # noqa: E402

NEED = 126


def seat_orders(q=K.QK):
    """每黨議員的排序（權重, 排序）。"""
    return {p: v for p, v in K.kr_orders(q).items() if p != K.O}


def pairwise(total, q=K.QK):
    parties = [p for p, n in total.items() if n]
    ords = seat_orders(q)
    P = {(a, b): 0.0 for a in parties for b in parties if a != b}
    for g in parties:
        for w, order in ords.get(g, [(1.0, [g])]):
            r = [c for c in order if c in parties] + [c for c in parties if c not in order]
            for i, a in enumerate(r):
                for b in r[i + 1:]:
                    P[(a, b)] += total[g] * w
    return parties, P


def head_of_gov(total, q=K.QK):
    parties, P = pairwise(total, q)
    for a in parties:
        if all(P[(a, b)] > P[(b, a)] for b in parties if b != a):
            return a, False, P
    wins = sorted(((P[(a, b)], a, b) for a in parties for b in parties if a != b and P[(a, b)] > P[(b, a)]), reverse=True)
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
    return next(c for c in parties if not any(t == c for _, t in locked)), True, P


def coalition(total, pm, q=K.QK):
    order = seat_orders(q)[pm][0][1]
    seq, acc = [], 0
    for p in order:
        if total.get(p, 0):
            seq.append(p)
            acc += total[p]
            if acc >= NEED:
                break
    return seq, acc


def report(title, total, q=K.QK):
    pm, cyc, P = head_of_gov(total, q)
    seq, acc = coalition(total, pm, q)
    rivals = sorted(((round(P[(b, pm)]), total[b], b) for b in total if b != pm and total[b]), reverse=True)
    rivals = [(v, b) for v, _, b in rivals]
    print(f"### {title}")
    print(f"全院 250：{K.fmt(total)}")
    print(f"首長：{pm}（循環 {cyc}）；對決：" + "、".join(f"對{b} {round(P[(pm, b)])}:{round(P[(b, pm)])}" for _, b in rivals))
    print(f"組閣聯盟／多數派政府（首長排序由近到遠）：{'＋'.join(seq)}＝{acc}")
    print(f"最強挑戰者：{rivals[0][1]} {rivals[0][0]} 席（建設性更新需 ≥{NEED}）")
    print()


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    old = sys.stdout
    sys.stdout = io.StringIO()   # 安靜地呼叫總統制夾的重算
    _, _, t24 = K.report("2024", K.DISTRICTS_2024, K.shares_2024())
    _, _, t25 = K.report("2025", K.swing_2025(), K.shares_2025())
    s20, l20, t20 = K.report("2020", K.DISTRICTS_2020, K.shares_2020())
    s16, l16, t16 = K.report("2016", K.DISTRICTS_2016, K.shares_2016(), q=K.Q_2016)
    import csv
    with open(os.path.join(PRES, "資料", "polls.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    base = next(x for x in rows if x["role"] == "基準")
    polls = [(f"{x['poll']} {x['fieldwork']}", POLL.run(POLL.ratios(base, x))[2]) for x in rows if x["role"] != "基準"]
    import 生態模型 as E   # 總統制夾的長期推估（第 3、5、8 屆）：同一套國會席次，比較首長與分立政府
    prov = K.shares_2024()
    w = {p: K.PROVINCES[p][0] for p in prov}
    nat = {k: sum(prov[p][k] * w[p] for p in prov) / sum(w.values()) for k in K.LIST_PARTIES}
    terms = []
    for t in E.TERMS:
        r = {k: E.PARTY_TERMS[t].get(k, 0) / nat[k] for k in K.LIST_PARTIES}
        terms.append((t, K.report(f"第 {t} 屆", None, *reversed(K.units_by_ratio(r)))[2], E.president(E.TERMS[t][0], E.TERMS[t][2])[0]))
    sys.stdout = old
    report("2024-04 國會（實際得票）", t24)
    report("2025-06 民意代理（總統得票擺動）", t25)
    report("2020-04 國會（實際得票；政黨名對到 2024 最接近者）", t20)
    report("2016-04 國會（經典；改革新黨欄＝國民之黨；議員排序用 2016 結構）", t16, K.Q_2016)
    for label, t in polls:
        report(f"{label} 民調", t)
    for t, tot, pres in terms:
        report(f"第 {t} 屆推估（總統制夾同一假設；該夾總統：{pres}）", tot)
    fp24 = K.list_national_2024()
    print(f"總統（直選、形式化；2024 名單票 × 參選方層）：{K._pfmt(K.president_list(fp24), fp24)}")


if __name__ == "__main__":
    main()
