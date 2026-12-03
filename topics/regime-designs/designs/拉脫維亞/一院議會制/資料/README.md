# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`lv-2018.csv`](lv-2018.csv) | 86 KB | 1,078 列；欄 區、市鎮、投票所、經度、緯度、有效票、AP、JV… | [`_build_lv2018.py`](../_build_lv2018.py) | [`生態模型.py`](../生態模型.py) |
| [`lv-2022.csv`](lv-2022.csv) | 97 KB | 1,055 列；欄 區、市鎮、投票所、經度、緯度、有效票、AP、AS… | [`_build_lv.py`](../_build_lv.py)、[`_build_lv2018.py`](../_build_lv2018.py)、[`_build_lv2026.py`](../_build_lv2026.py) | [`生態模型.py`](../生態模型.py) |
| [`lv-2026.csv`](lv-2026.csv) | 90 KB | 1,055 列；欄 區、市鎮、投票所、經度、緯度、有效票、AP、AS… | [`_build_lv2026.py`](../_build_lv2026.py) | [`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 2 列；欄 poll、fieldwork、n、JV、ZZS、AS、NA、S!… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_lv.py`](../_build_lv.py)：拉脫維亞 2022 國會（14. Saeima）逐投票所名單票 → 資料/lv-2022.csv。
- [`_build_lv2018.py`](../_build_lv2018.py)：拉脫維亞 2018 國會（13. Saeima）逐投票所名單票 → 資料/lv-2018.csv。
- [`_build_lv2026.py`](../_build_lv2026.py)：拉脫維亞 2026 國會（15. Saeima）→ 資料/lv-2026.csv（**推估**）。
