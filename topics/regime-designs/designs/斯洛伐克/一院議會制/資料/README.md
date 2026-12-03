# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`nrsr-2016.csv`](nrsr-2016.csv) | 506 KB | 5,992 列；欄 區、市鎮碼、投票區、經度、緯度、有效票、Smer、SaS… | — | [`生態模型.py`](../生態模型.py) |
| [`nrsr-2020.csv`](nrsr-2020.csv) | 482 KB | 5,998 列；欄 區、市鎮碼、投票區、經度、緯度、有效票、Aliancia、DobráVoľba… | [`_build_nrsr2020.py`](../_build_nrsr2020.py) | [`生態模型.py`](../生態模型.py) |
| [`nrsr-2023.csv`](nrsr-2023.csv) | 469 KB | 6,013 列；欄 區、市鎮碼、投票區、經度、緯度、有效票、Aliancia、Demokrati… | — | [`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 4 列；欄 poll、fieldwork、n、Smer、PS、Hlas、Slovensko、ZĽ… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_nrsr.py`](../_build_nrsr.py)：統計局 NRSR 逐投票區（tab03f：okrsok × 政黨）＋Wikidata LAU（P782）市鎮座標 → nrsr-YYYY.csv。 Usage: build.py TAB03F GEOCSV OUTCSV [YEAR]（政黨依官方編號對應，見 NUM）
- [`_build_nrsr2020.py`](../_build_nrsr2020.py)：統計局 NRSR 2020 tab03f（OBEC|OKRSOK|PS|P_HL_PS…，直線分隔）→ nrsr-2020.csv。 州與座標沿用 2023 檔的市鎮碼對應（同一套市鎮碼）；對不上的市鎮列為海外。 Usage: build2020.py TAB03F NRSR2023CSV OUTCSV
