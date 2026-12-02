# 01: 重現 A–E 人物社群

**What to build:** 研究者可將固定 A–E RDF 送入既有驗證與人物間分析關係流程，透過 HTTP/JSON 重現手算的無頻率加權距離、人物社群及重疊成員，並查出資料不足的原因。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [x] 固定案例中兩門獨立課程提供 R1 的 A–B、C–D，三個獨立社團提供 R2 的 A–B、B–C、C–D。好友事實提供 R3 的 A–C、C–E，血緣事實提供 R4 的 D–E。驗證後恰有六個直接配對。相同無序配對的同一類型只計一次，並保留所有適用的關係證據。
- [x] 以 R1=1、R2=2、R3=3、R4=5 示範，距離為已成立類型的權重總和取倒數。完整對稱矩陣可由結果核對。A–B、A–C、C–D、C–E 為 1/3，B–C 為 1/2，D–E 為 1/5，A–D、A–E、B–D、B–E 為 ∞，自身距離為 0。
- [x] 以門檻 0.5 和最小群規模 3 執行，保留六條連線，包含門檻邊界上的 B–C。列出所有符合規模的極大團，得到 `{A,B,C}`、`{C,D,E}`，只有 C 為重疊成員。小圖另驗收只有路徑連通且缺少群內直接連線時，回傳成功與空社群集合。
- [x] 人物 URI 是成員身分的依據。同名人物可區分，孤立人物仍在分析人口及矩陣中。結果可核對各配對的距離與狀態、實際選用類型、門檻、最小群規模、保留連線數、各群成員及重疊成員。
- [x] 有證據的關係判為成立。未列配對只有在涵蓋完整且判讀未受資料問題影響時才判為不成立。所選類型有未知配對時回報人物 URI、類型與缺少的資訊，該次執行標示為資料不足。補齊資料或明確改選完整類型後可重跑，縮減範圍的結果標示實際使用的類型。

## 重現方式

1. 將固定案例的 Turtle 與 JSON 放入測試後端的 `DATASET_DIR`。 [A–E RDF](../../../backend/tests/fixtures/aecommunity.ttl) · [涵蓋資料](../../../backend/tests/fixtures/aecommunity.json)
2. 呼叫 `POST /api/datasets/aecommunity/validations`，確認 `passed` 並取出 `version`。可用 `GET /api/datasets/aecommunity/relationship-analysis?data_version=<version>` 核對關係證據。
3. 呼叫 `POST /api/datasets/aecommunity/relationship-analysis/communities`，將 `data_version` 換成上一步的 `version`。省略 `weight_version` 時使用示範權重。

```json
{
  "data_version": "<version>",
  "selected_types": ["R1", "R2", "R3", "R4"],
  "threshold": 0.5,
  "minimum_size": 3
}
```

`distance_matrix` 的列與欄都依照 `people` 排序。無直接關係以 `"infinity"` 表示，未知距離以 `null` 表示。`insufficient_data` 會在 `missing` 列出受影響的配對，分群欄位為 `null`。完成但無社群時，`communities` 為 `[]`。
