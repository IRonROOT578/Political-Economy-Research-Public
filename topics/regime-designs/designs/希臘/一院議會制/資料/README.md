# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`gr-2019-07.csv`](gr-2019-07.csv) | 4 KB | 59 列；欄 選區、居民2021、現行席次、ND、SYRIZA、PASOK、KKE、EL… | [`_parse_wiki2019.py`](../_parse_wiki2019.py) | — |
| [`gr-2023-05.csv`](gr-2023-05.csv) | 4 KB | 59 列；欄 選區、居民2021、現行席次、ND、SYRIZA、PASOK、KKE、EL… | — | [`生態模型.py`](../生態模型.py) |
| [`gr-2023-06.csv`](gr-2023-06.csv) | 4 KB | 59 列；欄 選區、居民2021、現行席次、ND、SYRIZA、PASOK、KKE、Spartans… | [`_parse_wiki2019.py`](../_parse_wiki2019.py) | [`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 4 列；欄 poll、fieldwork、n、ND、SYRIZA、PASOK、KKE、Spartans… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_parse_wiki.py`](../_parse_wiki.py)：維基 June/May 2023 Greek parliamentary election 的 By constituency 表（百分比）＋選區表（居民、席次）→ CSV。 Usage: parse.py ELECTION.wiki CONSTITUENCIES.wiki OUTCSV
- [`_parse_wiki2019.py`](../_parse_wiki2019.py)：維基 2019 Greek parliamentary election 的 By region 表（每黨 %、± 兩欄）→ 資料/gr-2019-07.csv（經典大選）。
