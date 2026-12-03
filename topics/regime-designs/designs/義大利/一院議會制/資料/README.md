# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`camera-2006.csv`](camera-2006.csv) | 799 KB | 8,027 列；欄 大區、選區、單一選區、市鎮、序、有效票、M5S、PD… | [`_build_2013.py`](../_build_2013.py) | [`生態模型.py`](../生態模型.py) |
| [`camera-2008.csv`](camera-2008.csv) | 777 KB | 8,027 列；欄 大區、選區、單一選區、市鎮、序、有效票、M5S、PD… | [`_build_2013.py`](../_build_2013.py) | [`生態模型.py`](../生態模型.py) |
| [`camera-2013.csv`](camera-2013.csv) | 780 KB | 8,018 列；欄 大區、選區、單一選區、市鎮、序、有效票、M5S、PD… | [`_build_2013.py`](../_build_2013.py) | [`生態模型.py`](../生態模型.py) |
| [`camera-2018.csv`](camera-2018.csv) | 766 KB | 7,986 列；欄 大區、選區、單一選區、市鎮、序、有效票、M5S、PD… | [`_build_2013.py`](../_build_2013.py) | [`生態模型.py`](../生態模型.py) |
| [`camera-2022.csv`](camera-2022.csv) | 878 KB | 7,842 列；欄 大區、選區、單一選區、市鎮、序、有效票、FdI、PD… | [`_build_2013.py`](../_build_2013.py) | [`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 1 列；欄 poll、fieldwork、n、FdI、PD、M5S、FI、AVS… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_2013.py`](../_build_2013.py)：內政部眾議院逐市鎮名單得票（camera_italia-YYYYMMDD.txt）→ 資料/camera-YYYY.csv（經典大選，格式同 camera-2018.csv）。
