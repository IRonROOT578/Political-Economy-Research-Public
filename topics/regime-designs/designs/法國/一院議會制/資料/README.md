# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`legis-2012.csv`](legis-2012.csv) | 1,970 KB | 36,935 列；欄 省、選區、市鎮、經度、緯度、選舉人、各類極左、不屈法國系… | [`_build_2012.py`](../_build_2012.py) | [`政黨單位.py`](../政黨單位.py)、[`近期大選推估.py`](../近期大選推估.py) |
| [`legis-2017.csv`](legis-2017.csv) | 37 KB | 577 列；欄 省、選區、市鎮、經度、緯度、選舉人、國、左… | [`_build_2017.py`](../_build_2017.py) | [`近期大選推估.py`](../近期大選推估.py) |
| [`legis-2022.csv`](legis-2022.csv) | 1,761 KB | 35,429 列；欄 省、選區、市鎮、經度、緯度、選舉人、國、左… | [`_build_2012.py`](../_build_2012.py)、[`_build_2017.py`](../_build_2017.py)、[`_build_units.py`](../_build_units.py) | [`近期大選推估.py`](../近期大選推估.py) |
| [`legis-2024.csv`](legis-2024.csv) | 1,747 KB | 35,414 列；欄 省、選區、市鎮、經度、緯度、選舉人、國、左… | [`_build_units.py`](../_build_units.py) | [`民調推估.py`](../民調推估.py)、[`近期大選推估.py`](../近期大選推估.py) |
| [`polls.csv`](polls.csv) | 0 KB | 2 列；欄 poll、fieldwork、n、EXG、NFP、DVG、ECO、ENS… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_2012.py`](../_build_2012.py)：內政部 2012 國會選舉第一輪逐投票所（LG12_Bvot_T1T2.txt）→ 資料/legis-2012.csv（經典大選，政黨層級）。
- [`_build_2017.py`](../_build_2017.py)：內政部 2017 國會選舉第一輪逐選區結果（Leg_2017_Resultats_T1_c.xlsx，577 區）→ 資料/legis-2017.csv（經典大選）。
- [`_build_units.py`](../_build_units.py)：內政部國會第一輪：2024 逐投票所（bv24.csv＋逐選區檔對候選人回推選區）、2022 逐市鎮（subcom）→ 市鎮×選區 單位 CSV。 Usage: build.py DLDIR OUTDIR
