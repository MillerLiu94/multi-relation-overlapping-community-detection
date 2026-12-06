# 10: 保存 E5 空結果與人物屬性診斷

**What to build:** 研究者可查閱原正式 E5 為何在套用距離門檻前就沒有候選，並重跑獨立的人物屬性診斷，逐一核對候選人物集合是在初始概念中已存在，或是在加入關係屬性後才形成。

**Blocked by:** 09 完成正式 E1–E5 合成資料比較

**Status:** ready-for-agent

- [x] 保留正式 E5 的六筆原始結果，涵蓋三種資料規模與兩種頻率情境。查核各筆初始及重算概念僅涵蓋空集合與全體人物，並記錄兩者各自的排除原因及套用距離門檻前的候選數 0。
- [x] 以 18 人、同群通常互動較多的正式案例建立獨立對照，保存原始脈絡與替六人新增同一項興趣的脈絡。核對人物 URI、R1–R4 配對、對應 E4 距離矩陣、分群設定及候選規則一致。兩組的輸入與結果皆可查閱及重跑。
- [x] 保存兩組初始概念、未剪枝的一輪 RCA 重算概念、候選及排除原因。按人物 URI 的成員集合逐一比對候選是否已出現在初始概念，並列出支持候選的關係屬性及其涵蓋範圍。
- [x] 重跑可核對新增共同興趣的六人集合在縮放前已形成，縮放後符合候選規則，且該候選附帶的關係屬性均由全體人物滿足。

診斷報告：[閱讀結果](../../data/experiments/overlapping-community-detection/formal-runs/attribute-diagnostic/README.md)、[完整 JSON 對照](../../data/experiments/overlapping-community-detection/formal-runs/attribute-diagnostic/comparison.json)。以 python backend/experiments/run_e5_attribute_diagnostic.py 重跑。
