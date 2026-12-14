# A–E 五人案例展示資料

[comparison.json](comparison.json) 保存 A–E 的人物 URI、完整對稱距離矩陣、S0–S2 各階段的配對距離、保留連線數、RCA 候選、人物社群及重疊成員。原始 RDF 與中繼資料在 `../../records/`。

## 開啟 2D 互動關係圖

1. 將 [aecommunity.json](../../records/aecommunity.json) 與 [aecommunity.ttl](../../records/aecommunity.ttl) 複製到專案根目錄的 `data/datasets/`；或在啟動後端前把 `DATASET_DIR` 指向此 run 的 `records/`。
2. 依專案根目錄 README 啟動後端（`http://localhost:8000`）與前端（`http://localhost:5173`）。
3. 在前端選擇 ID 為 `aecommunity` 的資料集（選單顯示 `aecommun` 前綴、5 人）。
4. 左側工作列選擇「互動關係圖」。

## 核對重點

- 在「顯示關係」只勾選共同修課、共同社團、好友及血緣，可看到六個配對的 R1–R4 連線。
- 六個配對共八條關係：A–B（R1、R2）、A–C（R3）、B–C（R2）、C–D（R1、R2）、C–E（R3）、D–E（R4）。
- 點選人物節點可在檢視器核對 URI 與屬性；[comparison.json](comparison.json) 的 `people` 提供 A–E 與 URI 的對照。
- 門檻 `0.5`、最小群規模 3：`{A,B,C}` 與 `{C,D,E}`，C 為唯一重疊成員；B–C 距離剛好等於門檻，A–D 為 ∞。

## 檔案

- [comparison.json](comparison.json)：本案例的距離、分群與 S0–S2 結果。
- [原始 RDF](../../records/aecommunity.ttl) 與 [中繼資料](../../records/aecommunity.json)。
- [執行索引](../../manifest.json)：此次推理工作與兩案的紀錄索引。
