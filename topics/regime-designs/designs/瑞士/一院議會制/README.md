# 瑞士：一院議會制

本憲政設計最新更新：2026-12-12

> 繼承 `0-基本`＋`1-優化`（最低重要級；對應表未列，依使用者指示建立）。

**狀態**：資料（2023、2019、2015，經典 2007、2003、1999）、模型、席次圖、`00`–`14`、[`憲政架構圖`](憲政架構圖.md) 已完成；民調用 Sotomo 2026-09（2023 市鎮地理縮放）。

國民院一院 200＝單一 120（top-3 孔多賽、原則上不跨州）＋複數 80（7 大區聖拉古、無門檻）；過半 101。廢聯邦院；7 人合議的聯邦委員會改為單一首長，由全院記名排名選出、30 日預設值、建設性更新；預算自動延續。保留直接民主，改用三案排序（替代現狀方式），創制可提法律；修憲保留州多數；刪第 190 條，聯邦法律可受違憲審查（全體 2/3）。

## 近期大選與經典大選套新制

| 大選 | 現實 | 新制 | 首長 | 組閣聯盟／多數派政府（由近到遠） |
|---|---|---|---|---|
| 2023-10 | SVP 62、SP 41、Mitte 29、FDP 28、Grüne 23、GLP 10、EDU 2、EVP 2、MCG 2、Lega 1 | Mitte 86、FDP 32、SP 30、SVP 26、GLP 13、Grüne 9、EVP 2、MCG 2 | Mitte | Mitte＋EVP＋MCG＋FDP＝122 |
| 2019-10 | SVP 53、SP 39、FDP 29、Grüne 28、CVP 25、GLP 16、BDP 3、EVP 3、PdA 2、EDU 1、Lega 1 | CVP 64、FDP 43、SP 29、SVP 22、GLP 17、Grüne 12、BDP 10、EVP 1、Lega 1、PdA 1 | CVP | CVP＋EVP＋BDP＋Lega＋FDP＝119 |
| 2015-10 | SVP 65、SP 43、FDP 33、CVP 27、Grüne 11、BDP 7、GLP 7、EVP 2、Lega 2、MCG 1、PdA 1、其他 1 | CVP 62、FDP 54、SVP 30、BDP 19、SP 18、GLP 9、Grüne 6、EVP 1、Lega 1 | BDP | BDP＋CVP＋EVP＋FDP＝136 |
| 2007-10 | SVP 62、SP 43、FDP 35、CVP 31、Grüne 20、GLP 3、EVP 2、EDU 1、Lega 1、PdA 1、其他 1 | CVP 76、FDP 53、SVP 36、SP 23、Grüne 9、EVP 1、GLP 1、PdA 1 | CVP | CVP＋EVP＋FDP＝130 |
| 2003-10 | SVP 55、SP 52、FDP 40、CVP 28、Grüne 14、EVP 3、PdA 3、EDU 2、Lega 1、其他 1、右翼小黨 1 | CVP 69、FDP 65、SVP 29、SP 28、Grüne 6、EVP 2、PdA 1 | CVP | CVP＋EVP＋FDP＝136 |
| 1999-10 | SP 51、FDP 49、SVP 44、CVP 35、Grüne 9、EVP 3、PdA 3、Lega 2、其他 2、EDU 1、右翼小黨 1 | FDP 72、CVP 67、SVP 28、SP 26、Grüne 4、右翼小黨 2、PdA 1 | FDP | FDP＋SVP＋CVP＝167 |

數字與計算方式見 [`估計結果.md`](估計結果.md)；圖見 [`席次圖.md`](席次圖.md)。

## 檔案

規則：[`00`](00-讀法與政體選擇.md)–[`14`](14-近期大選重算.md)。

`生態模型.py`（模型，`--sweep` 敏感度、`--current` 現行規則重算）、`_build_ch.py`（BFS 逐市鎮 → `資料/ch-YYYY.csv`）、`估計結果.md`、`席次圖.md`、席次圖 SVG。
