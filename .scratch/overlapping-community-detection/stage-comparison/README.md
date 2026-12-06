# S0–S2 分群與 RCA 對照

此交付將一個已完成的 RDFS 加自訂規則推理工作接到全體人物分群與一輪 RCA。原 A–E 案例和 D–E 生物學手足變體各有獨立 RDF、涵蓋中繼資料與推理工作。比較結果分別保存階段事實狀態、R1–R4 涵蓋狀態、有效關係證據、距離、社群、重疊成員和 RCA 來源。

## 重跑

在專案根目錄執行：

```powershell
python backend/experiments/run_stage_comparison.py
```

每次執行會建立新的 `runs/<run-id>/`，不會覆寫舊紀錄。輸出的 `manifest.json` 指向保存的資料版本、驗證、推理工作、原始推論結果與比較 JSON。工作結果可用下列 API 取回：

```text
GET /api/datasets/{dataset_id}/inference-jobs/{job_id}
GET /api/datasets/{dataset_id}/inference-jobs/{job_id}/result
GET /api/datasets/{dataset_id}/inference-jobs/{job_id}/stage-community-comparison?stage=S0&stage=S1&stage=S2
```

對照固定採用 R1–R4 權重 `1、2、3、5`、門檻 `0.5`、最小群規模 `3`。距離只由各階段有效的 R1–R4 事實計算，不使用互動頻率。RCA 各階段共用 S0 人物脈絡與初始概念格，各自採用該階段通過驗證的配對。某類關係涵蓋不足時，RCA 仍使用已有證據的配對，並在 `insufficient_types` 標記該類型。其餘未知配對仍保持未知，該階段的社群結果標示為資料不足。

## 本次保存結果

- [本次執行清單](../../../data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/manifest.json)
- [原 A–E 對照](../../../data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/cases/aecommunity/comparison.json)
- [手足變體對照](../../../data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/cases/aecommunitySibling/comparison.json)
- [A–E 會議展示稿](meeting-demo.md)

本次 S0/S1/S2 皆來自各自單一完成的推理工作。原案 S0 與 S1 各保留 3 條連線；手足變體的 D–E 從 S0 的 `∞` 於 S1 變為 `1/5`。兩案 S2 都得到 `{A,B,C}`、`{C,D,E}`，只有 C 重疊。
