# 04: 按版本交接原始 RDF 快照

**What to build:** 研究者可讓推理模組按版本取用已保存的原始 RDF，並以資料集 ID、原始 RDF 快照版本及實際使用的 Schema 版本識別一次交接。推理結果可沿用這組識別回溯當次輸入。

**Blocked by:** None (can start immediately).

**Status:** completed

- [x] 沿用既有保存與讀取機制，能用資料集 ID 與指定快照版本取回對應的原始 RDF。當資料集目前版本變動後，仍可取回原先指定的快照。
- [x] 使用同一份快照搭配兩個可用的 Schema 版本建立交接，驗證兩次紀錄各自包含正確的資料集 ID、快照版本與當次 Schema 版本，並可由結果端沿用該組識別回查。
- [x] 核對交接及推理驗證前後的原始快照內容一致。無法取得指定版本時，清楚回報原因，避免用目前版本替代。
- [x] 新生成的資料集仍可追溯其完整生成設定、種子、產生器版本及命名資源版本。舊資料缺少生成設定或其他歷史資訊時標示未知，仍可使用已保存的原始 RDF。
- [x] 透過已保存資料的讀取與交接驗證上述行為。正式 Schema 的選定、推理執行及推理結果保存與瀏覽由推理模組負責。
- [x] 每個新增或修改的實作與測試原始碼檔案均不超過 200 行。

## Comments

- 收尾稽核（2026-12-12）確認 `backend/app/datasets/handoffs.py` 建立含 `dataset_id`、`data_version`、`schema_version` 的交接紀錄，並在建立前先讀取指定快照；`test_dataset_handoffs_api.py` 驗同一快照可搭配兩個 Schema；`validation/history.py` 以內容雜湊定版本。`backend` 完整 pytest 套件通過，狀態改為 completed。
