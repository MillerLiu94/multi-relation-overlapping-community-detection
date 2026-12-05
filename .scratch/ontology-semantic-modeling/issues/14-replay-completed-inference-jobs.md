# 14: 用原始版本重跑已完成的工作

**What to build:** 研究者可從成功工作的紀錄取回當時的確切版本與實際結果，並用相同的輸入與設定重跑，以核對兩次推理是否得到等價 RDF 圖。

**Blocked by:** 12 — 在同一次工作比較共同修課與共同社團

**Status:** completed

- [x] 從完成紀錄可查閱當時的資料集與 Schema 版本、外部公理依賴、引擎版本與設定、推理模式、規則版本和領域詞彙白名單，以及當時保存的實際結果。
- [x] 兩種推理模式都能以完成紀錄中的版本及設定再次送出背景工作。即使目前預設的資料或版本已更新，重跑仍使用該次保存的輸入。必要版本無法取得時，明確顯示缺少哪個版本。
- [x] 依 RDFS-T07 對照原始圖及各階段 RDF 圖等價，包含具空白節點或 Turtle 排序不同時的等價判定。重跑有自己的工作紀錄，原始 RDF 和前一次已保存的結果可照常回查。

## Comments

- 提供 `POST /api/datasets/{dataset_id}/inference-jobs/{job_id}/replay` 與完成工作頁面的「重跑此工作」按鈕；新工作沿用固定輸入與設定，逐階段保存 RDF 圖等價結果。
- 後端 `backend/tests/test_inference_replay.py`、前端 `frontend/tests/inference-replay.spec.js` 覆蓋兩種模式、版本缺失、空白節點與序列化差異。完整測試與審查結果記於 issue 15 的驗收紀錄。
