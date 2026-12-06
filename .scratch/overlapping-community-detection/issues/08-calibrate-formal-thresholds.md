# 08: 用預備資料定案正式門檻

**What to build:** 研究者可用預備資料試跑 E2–E4，查閱門檻與保留連線數的關係，定案可供正式比較重複使用的門檻組與報表格式。

**Blocked by:** 04 加入 E1 單一關係與 E2 等量關係比較、05 加入 E4 頻率加權分群

**Status:** ready-for-human

- [x] 用可重跑的預備資料與已知設定試跑 E2–E4，保存每個門檻的設定及保留連線數，可核對由嚴到鬆的圖稀疏程度變化。
- [x] 依試跑結果記錄正式 E2–E4 共用的由嚴到鬆門檻組，以及保留連線數的報表格式。定案紀錄可追溯試跑輸入與結果，並於正式執行前建立。
- [x] 正式資料的預期人物社群只供評分。定案紀錄同時載明正式合成資料擬採用的規模及重疊配置，供正式執行建立資料。

定案與試跑明細：[門檻定案](../../data/experiments/overlapping-community-detection/formal-runs/calibration/threshold-decision.md)、[完整門檻報表](../../data/experiments/overlapping-community-detection/formal-runs/calibration/threshold-report.json)、[可重跑執行器](../../../backend/experiments/run_formal_experiments.py)。
