# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`ogy-2022.csv`](ogy-2022.csv) | 632 KB | 10,244 列；欄 區、投票所、經度、緯度、有效票、FIDESZ、EGYSÉG、MI… | — | [`生態模型.py`](../生態模型.py) |
| [`ogy-2026.csv`](ogy-2026.csv) | 633 KB | 10,023 列；欄 區、投票所、經度、緯度、有效票、TISZA、FIDESZ、MI… | — | [`生態模型.py`](../生態模型.py) |
| [`polls.csv`](polls.csv) | 0 KB | 4 列；欄 poll、fieldwork、n、TISZA、FIDESZ、MI、DK、MKKP… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_ogy.py`](../_build_ogy.py)：NVI vtr 逐投票所名單票（SzavkorJkv）＋投票所中心座標 → ogy-YYYY.csv；海外郵寄票（ListasJkv 的 level_szavazat）另成一列。 Usage: build.py DIR OUTCSV [CENTRUM.json]（2022 沿用 2026 的投票所座標；NVI 市鎮代碼兩屆相同）
- [`_fetch_nvi.py`](../_fetch_nvi.py)：NVI vtr 逐投票所（SzavkorJkv-縣-市鎮.json）批次下載。Usage: fetch.py YEAR OUTDIR
