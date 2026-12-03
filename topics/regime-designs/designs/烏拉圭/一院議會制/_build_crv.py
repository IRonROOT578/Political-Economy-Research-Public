"""選舉法院（Corte Electoral）國家選舉「desglose de votos」→ 資料/crv-YYYY.csv。

    python -I _build_crv.py <desglose-de-votos.csv> <年份>

來源：catalogodatos.gub.uy「Elecciones Nacionales 2024／2019」的 Desglose de votos（CSV）：每列是一個投票所（CRV）
內某黨（Lema）某張選票（hoja）的票數，TipoRegistro＝HOJA_EN（投選票）或 VOTO_LEMA（只投黨名）。兩者合計＝該黨得票。
本檔依政黨層級加總（黨內派系、選票合併），輸出一列一個投票所：省、系列、投票所、有效黨票、各黨得票。
地理順序：省 → 系列（選舉人依登記系列分投票所）→ 投票所號。
"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(path, year):
    sys.stdout.reconfigure(encoding="utf-8")
    votes = collections.defaultdict(collections.Counter)
    serie = {}
    nat = collections.Counter()
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r["TipoRegistro"] not in ("HOJA_EN", "VOTO_LEMA"):
            continue
        k = (r["Departamento"], int(r["CRV"]))
        n = int(r["CantidadVotos"] or 0)
        votes[k][r["Lema"]] += n
        nat[r["Lema"]] += n
        serie[k] = r["Series"]
    cols = [p for p, _ in nat.most_common()]
    rows = sorted(votes, key=lambda k: (k[0], serie[k], k[1]))
    os.makedirs(os.path.join(HERE, "資料"), exist_ok=True)
    with open(os.path.join(HERE, "資料", f"crv-{year}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["省", "系列", "投票所", "有效黨票"] + cols)
        for k in rows:
            w.writerow([k[0], serie[k], k[1], sum(votes[k].values())] + [votes[k][c] for c in cols])
    tot = sum(nat.values())
    print(year, "投票所", len(rows), "黨票", tot)
    print({p: (v, round(100 * v / tot, 2)) for p, v in nat.most_common(8)})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
