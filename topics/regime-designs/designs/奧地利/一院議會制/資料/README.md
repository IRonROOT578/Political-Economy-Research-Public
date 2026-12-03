# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`nr-1999.csv`](nr-1999.csv) | 179 KB | 2,381 列；欄 gkz、land、name、eligible、valid、ÖVP、SPÖ、FPÖ… | [`_build_csv.py`](../_build_csv.py)、[`_build_old.py`](../_build_old.py) | [`生態模型.py`](../生態模型.py) |
| [`nr-2002.csv`](nr-2002.csv) | 180 KB | 2,381 列；欄 gkz、land、name、eligible、valid、ÖVP、SPÖ、FPÖ… | [`_build_csv.py`](../_build_csv.py)、[`_build_old.py`](../_build_old.py) | [`生態模型.py`](../生態模型.py) |
| [`nr-2017.csv`](nr-2017.csv) | 179 KB | 2,122 列；欄 gkz、land、name、eligible、valid、ÖVP、SPÖ、FPÖ… | [`_build_csv.py`](../_build_csv.py)、[`_build_old.py`](../_build_old.py) | [`生態模型.py`](../生態模型.py) |
| [`nr-2019.csv`](nr-2019.csv) | 166 KB | 2,118 列；欄 gkz、land、name、eligible、valid、ÖVP、SPÖ、FPÖ… | [`_build_csv.py`](../_build_csv.py)、[`_build_old.py`](../_build_old.py) | [`生態模型.py`](../生態模型.py) |
| [`nr-2024.csv`](nr-2024.csv) | 164 KB | 2,115 列；欄 gkz、land、name、eligible、valid、ÖVP、SPÖ、FPÖ… | [`_build_csv.py`](../_build_csv.py)、[`_build_old.py`](../_build_old.py) | [`生態模型.py`](../生態模型.py) |
| [`nr2017-bmi.xlsx`](nr2017-bmi.xlsx) | 1,044 KB |  | — | [`_build_csv.py`](../_build_csv.py) |
| [`nr2019-bmi.xlsx`](nr2019-bmi.xlsx) | 1,067 KB |  | — | [`_build_csv.py`](../_build_csv.py) |
| [`nr2024-bmi.xlsx`](nr2024-bmi.xlsx) | 489 KB |  | — | [`_build_csv.py`](../_build_csv.py)、[`_fetch_bmi.py`](../_fetch_bmi.py) |

## 產生程式說明

- [`_build_csv.py`](../_build_csv.py)：BMI xlsx → 資料/nr-YYYY.csv（市鎮；Briefwahl 按同政治區有效票比例併入）。
- [`_build_old.py`](../_build_old.py)：BMI 1999、2002 國民議會選舉最終結果（.xls，逐市鎮；維也納逐區）→ 資料/nr-YYYY.csv。
