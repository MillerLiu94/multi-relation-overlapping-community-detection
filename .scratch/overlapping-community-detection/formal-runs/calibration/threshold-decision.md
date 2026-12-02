# 正式門檻定案

定案日：2026-11-29。正式執行開始前完成。

## 預備試跑

輸入為 `backend/tests/fixtures/aecommunity.ttl`，示範權重 R1=1、R2=2、R3=3、R4=5，最小群規模 3。E4 兩組使用同一 RDF、人物與觀察期間（2026-01-01 至 2026-01-31）；只更換事件頻率情境。完整設定、事件與 API 結果見 `manifest.json` 指向的紀錄。

| 模式 | 頻率情境 | 門檻 | 保留連線數 | 人物社群 |
|---|---|---:|---:|---|
| E2 | none | 0.1 | 0 | [] |
| E2 | none | 0.2 | 0 | [] |
| E2 | none | 0.3 | 0 | [] |
| E2 | none | 0.4 | 0 | [] |
| E2 | none | 0.5 | 2 | [] |
| E2 | none | 0.7 | 2 | [] |
| E2 | none | 1.0 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E3 | none | 0.1 | 0 | [] |
| E3 | none | 0.2 | 1 | [] |
| E3 | none | 0.3 | 1 | [] |
| E3 | none | 0.4 | 5 | [['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E3 | none | 0.5 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E3 | none | 0.7 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E3 | none | 1.0 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | assortative | 0.1 | 2 | [] |
| E4 | assortative | 0.2 | 3 | [] |
| E4 | assortative | 0.3 | 3 | [] |
| E4 | assortative | 0.4 | 5 | [['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | assortative | 0.5 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | assortative | 0.7 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | assortative | 1.0 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | balanced | 0.1 | 0 | [] |
| E4 | balanced | 0.2 | 3 | [] |
| E4 | balanced | 0.3 | 3 | [] |
| E4 | balanced | 0.4 | 5 | [['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | balanced | 0.5 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | balanced | 0.7 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |
| E4 | balanced | 1.0 | 6 | [['https://example.org/ae-community/A', 'https://example.org/ae-community/B', 'https://example.org/ae-community/C'], ['https://example.org/ae-community/C', 'https://example.org/ae-community/D', 'https://example.org/ae-community/E']] |

## 定案

E2–E4 共用由嚴到鬆門檻 `[0.2, 0.4, 0.5, 1.0]`，每次最少三人；正式連線數報表固定列模式、頻率情境、門檻、保留連線數與人物社群。門檻同時涵蓋嚴格稀疏區、中段變化、五人案例基準附近與寬鬆端，並在預備結果中跨過不同連線數。

正式預期社群只用於完成分群後的 ONMI 與重疊成員評分，門檻選擇及候選產生不讀取預期社群。正式合成資料配置為 12、18、24 人，兩個預期群各為 6、10、15 人；交集分別 0、2、6 人（交集占聯集 0%、11.1%、25%）。

依已驗收的一輪 RCA 流程，正式 E5 固定執行一輪，完成第一次縮放及候選提出後停止，不做剪枝；最小群規模為三人。
