# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`cl-2017.csv`](cl-2017.csv) | 265 KB | 2,149 列；欄 大區、眾議員選區、市鎮、投票所、經度、緯度、國會有效票、C_DEM… | — | [`生態模型.py`](../生態模型.py) |
| [`cl-2025.csv`](cl-2025.csv) | 587 KB | 3,496 列；欄 大區、眾議員選區、市鎮、投票所、經度、緯度、國會有效票、C_AMA… | — | [`生態模型.py`](../生態模型.py) |

## 產生程式說明

- [`_build_cl.py`](../_build_cl.py)：SERVEL 逐投票桌（眾議員 DIPUTADOS_DISTRITO_*.xlsx；總統 PRESIDENTE_*.xlsx）→ cl-YYYY.csv（逐投票所 local de votación）。 座標：Wikidata 智利市鎮（Q1840161）西文名稱對應。 Usage: build.py YEAR DIP_GLOB PRES_CHILE PRES_EXT GEO_CSV OUT_CSV
- [`_xlsx.py`](../_xlsx.py)：極簡 xlsx 讀取器（只讀第一張工作表的儲存格值）。
