# 09: 完成正式 E1–E5 合成資料比較

**What to build:** 研究者可在不同規模及重疊程度的合成資料上完成正式 E1–E5 比較，取得可重跑的分群結果，並逐情境檢視整體分數與重疊成員辨識。

**Blocked by:** 06 以 RCA 候選人物集合執行 E5、07 評估人物社群與重疊成員、08 用預備資料定案正式門檻

**Status:** ready-for-human

- [x] 正式執行前，取得並記錄一輪 RCA 驗收後定案的正式 E5 迭代與停止條件，並確認正式 E5 採用這組規則。使用預備資料定案的門檻、規模、重疊配置及報表格式。
- [x] 準備多組有預期人物社群的合成資料，涵蓋不同規模及重疊程度。每一 RDF 快照與共同觀察期間各有兩份帶日期的事件資料，一份讓同群通常互動較多，一份讓同群與跨群互動頻率接近。每筆事件有兩位人物與單一主要類型。
- [x] 各組固定 RDF 快照、人物集合、Schema、推導規則與分析策略。E3–E5 共用權重版本，E2–E4 共用門檻組及最小群規模。E4 與 E5 逐頻率情境及門檻使用相同事件、完整觀察依據、距離矩陣與最小群規模。
- [x] 正式資料的預期人物社群只交給評分。交付並保存各組的執行紀錄、保留連線數、人物社群、重疊成員、ONMI 及逐人辨識結果，可對照 E1–E4 的關係與頻率差異及 E4／E5 的候選範圍差異。
- [x] 用保存的紀錄重跑正式案例，核對各組設定、配對距離、人物社群及 E5 候選來源。未剪枝的 RCA 與分群結果皆可查閱。

正式比較總覽：[正式結果報表](../../data/experiments/overlapping-community-detection/formal-runs/formal-report.json)、[可重跑案例與原始輸入](../../data/experiments/overlapping-community-detection/formal-runs/manifest.json)、[門檻及 E5 停止條件](../../data/experiments/overlapping-community-detection/formal-runs/calibration/threshold-decision.md)、[執行器](../../../backend/experiments/run_formal_experiments.py)。每筆執行、評分與重跑核對均保存於 `../../data/experiments/overlapping-community-detection/formal-runs/`。

平衡情境為每個在 RDF 中成立的 R3 配對安排兩次互動。三個案例在 E4 實際使用的同群和跨群 R3 配對中，平均均為 2 次。正式報表採用修正後重跑的 E4／E5 結果。修正前的事件及執行紀錄可從[首批執行清單](../../data/experiments/overlapping-community-detection/formal-runs/manifest-initial.json)取回。
