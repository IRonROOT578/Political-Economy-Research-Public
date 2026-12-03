# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`polls.csv`](polls.csv) | 0 KB | 4 列；欄 poll、fieldwork、n、PiS、KO、PL2050、PSL、Lewica… | — | [`民調推估.py`](../民調推估.py) |
| [`sejm-2007.csv`](sejm-2007.csv) | 1,783 KB | 25,476 列；欄 區、TERYT、投票所、經度、緯度、有效票、PiS、PO… | [`_build_classic.py`](../_build_classic.py) | [`生態模型.py`](../生態模型.py) |
| [`sejm-2011.csv`](sejm-2011.csv) | 1,876 KB | 25,993 列；欄 區、TERYT、投票所、經度、緯度、有效票、PiS、PO… | [`_build_classic.py`](../_build_classic.py) | [`生態模型.py`](../生態模型.py) |
| [`sejm-2015.csv`](sejm-2015.csv) | 2,097 KB | 27,857 列；欄 區、TERYT、投票所、經度、緯度、有效票、PiS、PO… | [`_build_classic.py`](../_build_classic.py) | [`生態模型.py`](../生態模型.py) |
| [`sejm-2019.csv`](sejm-2019.csv) | 1,926 KB | 27,415 列；欄 區、TERYT、投票所、經度、緯度、有效票、PiS、KO… | [`_build_classic.py`](../_build_classic.py) | [`生態模型.py`](../生態模型.py) |
| [`sejm-2023.csv`](sejm-2023.csv) | 2,243 KB | 31,495 列；欄 區、TERYT、投票所、經度、緯度、有效票、PiS、KO… | [`_build_classic.py`](../_build_classic.py) | [`生態模型.py`](../生態模型.py) |

## 產生程式說明

- [`_build_classic.py`](../_build_classic.py)：KBW 歷史資料庫 眾議院逐投票所名單票（xls）→ 資料/sejm-YYYY.csv（經典大選，格式同 sejm-2015.csv）。
- [`_build_sejm.py`](../_build_sejm.py)：PKW 眾議院 逐投票所（wyniki_gl_na_listy_po_obwodach_sejm）→ sejm-YYYY.csv。 區＝本夾 12 個國內區＋海外；座標＝Wikidata P1653（TERYT 7 碼）前 6 碼平均。 Usage: build.py YEAR CSV GEOCSV OUTCSV
