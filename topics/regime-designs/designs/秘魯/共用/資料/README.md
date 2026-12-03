# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`eg-2021.csv`](eg-2021.csv) | 768 KB | 4,727 列；欄 區、省、UBIGEO、塊、經度、緯度、國會有效票、C_AP… | [`_build_eg2021.py`](../_build_eg2021.py) | [`生態模型.py`](../生態模型.py) |
| [`eg-2026.csv`](eg-2026.csv) | 464 KB | 4,727 列；欄 區、省、UBIGEO、塊、經度、緯度、國會有效票、C_FP… | — | [`生態模型.py`](../生態模型.py) |

## 產生程式說明

- [`_build_eg2021.py`](../_build_eg2021.py)：ONPE 2021 逐投票桌（datosabiertos.gob.pe：EG2021_Congresal.csv、Resultados por mesa EG2021.csv）→ eg-2021.csv。 單位＝同一區（UBIGEO，RENIEC 碼）內依投票桌號每 25 桌合併；座標＝ubigeo_distrito.csv（jmcastagnetto/ubigeo-peru-aumentado，reniec 欄）。 國會名單票（C_ 欄）與總統第一輪票（P_ 欄）放在同一列。只計已計入的投票桌（CONTABILIZADA、COMPUTADA RESUELTA、ACTA RESUELTA）。 Usage: build.py CONG_CSV PRES_CSV GEO_CSV OUT_CSV
- [`_build_eg2026.py`](../_build_eg2026.py)：秘魯 2026：ONPE 結果網站擋自動存取，只有維基的全國眾議院得票與各省總統第一輪。 推估逐單位國會票：每個 2026 政黨沿用 2021 年「母黨」的單位分布（省內差異）， 用 2026 各省總統第一輪調整省級總量（有省別資料的 7 黨），最後縮放到 2026 全國眾議院得票。 Usage: build2026.py EG2021_CSV WIKI OUT_CSV
