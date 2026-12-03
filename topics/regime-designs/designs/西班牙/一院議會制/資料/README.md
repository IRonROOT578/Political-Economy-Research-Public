# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`congreso-198210.csv`](congreso-198210.csv) | 589 KB | 7,935 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-199603.csv`](congreso-199603.csv) | 593 KB | 8,097 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-200403.csv`](congreso-200403.csv) | 611 KB | 8,109 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-201111.csv`](congreso-201111.csv) | 633 KB | 8,116 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-201512.csv`](congreso-201512.csv) | 660 KB | 8,122 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-201606.csv`](congreso-201606.csv) | 658 KB | 8,124 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-2019.csv`](congreso-2019.csv) | 664 KB | 8,131 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-201904.csv`](congreso-201904.csv) | 667 KB | 8,131 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`congreso-2026.csv`](congreso-2026.csv) | 694 KB | 8,131 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE…（暫估） | [`_build_2026.py`](../_build_2026.py) | — |
| [`congreso-2023.csv`](congreso-2023.csv) | 659 KB | 8,131 列；欄 省碼、自治區碼、市鎮碼、市鎮、經度、緯度、選舉人、PSOE… | [`_build_classic.py`](../_build_classic.py) | — |
| [`polls.csv`](polls.csv) | 1 KB | 6 列；欄 poll、fieldwork、n、PP、PSOE、VOX、SUMAR、ERC… | — | [`民調推估.py`](../民調推估.py) |

## 產生程式說明

- [`_build_2026.py`](../_build_2026.py)：2026-11 省級得票（politicaelectoral.com 彙整，來源內政部）× 2023-07 各黨省內市鎮分布 → 資料/congreso-2026.csv（暫估，逐市鎮檔公布後重建）。

- [`_build_classic.py`](../_build_classic.py)：內政部 infoelectoral 眾議院逐市鎮檔（03 候選名單、05 市鎮總表、06 市鎮得票）→ 資料/congreso-YYYYMM.csv（經典大選）。
