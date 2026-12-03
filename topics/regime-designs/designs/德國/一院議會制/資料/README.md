# 資料

> 自動產生的檔案清單（2026-11-28）；內容說明看產生程式的開頭說明。下載的原始檔不入庫。

| 檔 | 大小 | 列數與欄 | 產生程式 | 讀取程式 |
|---|--:|---|---|---|
| [`bt-2021.csv`](bt-2021.csv) | 29 KB | 299 列；欄 land_code、land、wk_nr、wk_name、valid、SPD、CDU、GRÜNE… | [`_build_csv.py`](../_build_csv.py) | [`生態模型.py`](../生態模型.py) |
| [`bt-2025.csv`](bt-2025.csv) | 30 KB | 299 列；欄 land_code、land、wk_nr、wk_name、valid、SPD、CDU、GRÜNE… | [`_build_csv.py`](../_build_csv.py) | — |
| [`btw2021_kerg2.csv`](btw2021_kerg2.csv) | 1,977 KB | 18,827 列；欄 (c) Der Bundeswahlleiter、 Wiesbaden 2021;;;;;;;;;;;;;;;; | [`_build_csv.py`](../_build_csv.py) | — |
| [`btw25_kerg2.csv`](btw25_kerg2.csv) | 1,765 KB | 15,626 列；欄 (c) Die Bundeswahlleiterin、 Wiesbaden 2025;;;;;;;;;;;;;;;; | [`_build_csv.py`](../_build_csv.py) | — |
| [`wbz-1990.csv`](wbz-1990.csv) | 31 KB | 328 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-1998.csv`](wbz-1998.csv) | 31 KB | 328 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2002.csv`](wbz-2002.csv) | 28 KB | 299 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2005.csv`](wbz-2005.csv) | 28 KB | 299 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2009.csv`](wbz-2009.csv) | 28 KB | 299 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2013.csv`](wbz-2013.csv) | 1,373 KB | 16,725 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2017.csv`](wbz-2017.csv) | 1,353 KB | 16,300 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2021.csv`](wbz-2021.csv) | 1,199 KB | 13,812 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |
| [`wbz-2025.csv`](wbz-2025.csv) | 1,170 KB | 13,412 列；欄 land_code、land、wk_nr、unit、name、valid、SPD、CDU… | [`_build_kerg.py`](../_build_kerg.py) | [`生態模型.py`](../生態模型.py) |

## 產生程式說明

- [`_build_csv.py`](../_build_csv.py)：從 btw25_kerg2.csv 抽出 Wahlkreis 級 Zweitstimme → 資料/bt-2025.csv
- [`_build_kerg.py`](../_build_kerg.py)：聯邦選舉主任歷屆「逐選區（Wahlkreis）最終結果」btwYYYY_kerg.csv → 資料/wbz-YYYY.csv（模型格式，一個選區一列）。
- [`_build_wbz.py`](../_build_wbz.py)：Bundeswahlleiterin Wahlbezirksstatistik（btwYY_wbz_ergebnisse.csv）→ 逐投票區 Zweitstimme CSV。 郵寄投票區（Bezirksart 5）的票，按同一池（同選區、同市鎮；找不到則同 Verbandsgemeinde、同 Kreis、同選區） 各實體投票區的「Wahlberechtigte mit Sperrvermerk (A2)」（已領郵寄選票者）比例分回。 實體投票區再依「投票區號 // 100」併成小單位（大城市約等於城區；小市鎮＝整個市鎮）。 Usage: build.py WBZCSV LANDREF OUTCSV
- [`_build_wbz_old.py`](../_build_wbz_old.py)：Bundeswahlleiterin Wahlbezirksstatistik 2013、2017 舊格式（Zweitstimmen 單獨一檔、無市鎮名稱欄）→ wbz-YYYY.csv。 做法同 _build_wbz.py：郵寄投票區（Bezirksart 5）按同池實體投票區的 A2（已領郵寄選票）比例分回；投票區號 //100 合併。 Usage: build_old.py ZWEITCSV ENCODING LANDREF OUTCSV
- [`_fetch_bwl.py`](../_fetch_bwl.py)：Fetch Bundestag 2025 Wahlkreis CSV from Bundeswahlleiterin.
