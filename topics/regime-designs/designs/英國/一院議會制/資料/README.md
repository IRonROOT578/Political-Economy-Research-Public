# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`ep-2019.csv`](ep-2019.csv) | 57 KB | 650 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_ep2019.py`](../_build_ep2019.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-197402.csv`](ge-197402.csv) | 51 KB | 641 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_hoc.py`](../_build_hoc.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-1983.csv`](ge-1983.csv) | 52 KB | 651 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_hoc.py`](../_build_hoc.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-1997.csv`](ge-1997.csv) | 54 KB | 659 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_hoc.py`](../_build_hoc.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-2015.csv`](ge-2015.csv) | 57 KB | 650 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_hoc.py`](../_build_hoc.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-2017.csv`](ge-2017.csv) | 55 KB | 650 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_hoc.py`](../_build_hoc.py) | [`生態模型.py`](../生態模型.py) |
| [`ge-2019.csv`](ge-2019.csv) | 55 KB | 650 列；欄 地區、選區、經度、緯度、有效票、Con、Lab、LD… | [`_build_ep2019.py`](../_build_ep2019.py)、[`_build_hoc.py`](../_build_hoc.py) | [`_fix_ge2024.py`](../_fix_ge2024.py)、[`生態模型.py`](../生態模型.py) |
| [`ge-2024.csv`](ge-2024.csv) | 60 KB | 650 列；欄 地區、選區、經度、緯度、有效票、Lab、Con、Reform… | [`_build_hoc.py`](../_build_hoc.py) | [`_fix_ge2024.py`](../_fix_ge2024.py)、[`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 2 列；欄 poll、fieldwork、n、Lab、Con、Reform、LD、Green… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_ep2019.py`](../_build_ep2019.py)：2019-05 歐洲議會選舉（大不列顛 11 區、比例代表名單票）估計到 2010–2019 年的 632 個國會選區 → 資料/ep-2019.csv。
- [`_build_hoc.py`](../_build_hoc.py)：下議院圖書館的逐選區大選結果 → ge-197402.csv、ge-1983.csv、ge-1997.csv、ge-2015.csv（格式同 ge-2019.csv）。
- [`_fix_ge2024.py`](../_fix_ge2024.py)：補 資料/ge-2024.csv 缺的兩區（原表解析失敗）：Chorley（議長選區）、North Norfolk。
