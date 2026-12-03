"""維基 2015 Singaporean general election 的 By constituency 表 → 印出 生態模型.py 用的 GE2015 選區表（經典大選）。

    python -I _parse_wiki2015.py <2015_Singaporean_general_election.wiki>

表內每個選區：席次、選民數、各黨得票（引選舉局公報）。地區（CDC）沿用 生態模型.py GE2020 的同名選區；
2015 年才有的 Fengshan、Punggol East、Sengkang West 依地理放東南、東北、東北。
Tanjong Pagar 集選區 2015 年不戰而勝，沒有得票，另在模型裡假設。
"""
import re
import sys

PARTY = {"People's Action Party": "PAP", "Workers' Party": "WP", "Singapore Democratic Party": "SDP",
         "National Solidarity Party": "NSP", "Singapore People's Party": "SPP", "Reform Party": "RP",
         "Singapore Democratic Alliance": "SDA", "Singaporeans First": "SF", "People's Power Party": "PPP",
         "Democratic Progressive Party": "DPP", "Independent": "IND"}


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    t = open(path, encoding="utf-8").read()
    i = t.index("===By constituency===")
    j = t.index("\n|}", i)
    body = re.sub(r"\n\s*\|\|", " ||", t[i:j])   # 有些候選人列在「||」前換行
    out, cur = {}, None
    for line in body.splitlines():
        m = re.match(r"\|rowspan=\d+ \|\[\[[^|\]]*\|([^\]]+?) (SMC|GRC)\]\]", line)
        if m:
            cur = m.group(1).strip()
            out[cur] = [m.group(2), None, None, {}]
            continue
        if cur is None:
            continue
        m = re.match(r"\|rowspan=\d+ \|([\d,]+)\s*$", line)
        if m:
            n = int(m.group(1).replace(",", ""))
            if out[cur][1] is None:
                out[cur][1] = n
            elif out[cur][2] is None:
                out[cur][2] = n
            continue
        m = re.match(r"\|\s*(?:\[\[)?([^|\]<]+?)(?:\|[^\]]*)?(?:\]\])?\s*(?:<small>.*?</small>)?\s*\|\|.*\|\|\s*'*([\d,]+)'*\s*$", line)
        if m and out[cur][3] is not None:
            name = m.group(1).strip()
            p = next((v for k, v in PARTY.items() if name.startswith(k.split("'")[0]) and k in name or name == k), None)
            if p is None:
                p = next((v for k, v in PARTY.items() if k.startswith(name) or name.startswith(k)), "IND" if "Independent" in name else None)
            if p:
                out[cur][3][p] = out[cur][3].get(p, 0) + int(m.group(2).replace(",", ""))
    for c, (kind, seats, voters, v) in out.items():
        print(f'    "{c}": ({kind!r}, {seats}, {voters}, {v}),')
    print(len(out), "選區", sum(s for _, s, _, _ in out.values()), "席")


if __name__ == "__main__":
    main(sys.argv[1])
