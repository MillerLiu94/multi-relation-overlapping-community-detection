# E5 空結果與人物屬性診斷

重跑：python .scratch/overlapping-community-detection/run_e5_attribute_diagnostic.py

原正式 E5 六筆原始執行紀錄仍保存在 formal-runs/store/community-experiments/。

## 正式 E5 空結果

| 案例 | 頻率 | 人數 | 原始紀錄 | 初始／重算範圍 | 排除原因 | 門檻前候選 |
| --- | --- | ---: | --- | --- | --- | ---: |
| small | assortative | 12 | [d023cb2cc7f14d47a230e5230b57ba9c](../store/community-experiments/formal812/d023cb2cc7f14d47a230e5230b57ba9c.json) | [0, 12] / [0, 12] | below_minimum_size；covers_all_people | 0 |
| small | balanced | 12 | [c88bcc5862ca4684a8aadfcc71a7877d](../store/community-experiments/formal812/c88bcc5862ca4684a8aadfcc71a7877d.json) | [0, 12] / [0, 12] | below_minimum_size；covers_all_people | 0 |
| medium | assortative | 18 | [af2f8f12d3c94490a25ce4e6162fe886](../store/community-experiments/formal916/af2f8f12d3c94490a25ce4e6162fe886.json) | [0, 18] / [0, 18] | below_minimum_size；covers_all_people | 0 |
| medium | balanced | 18 | [0e50ba1fb78f4ed4ae066c28110bcfd0](../store/community-experiments/formal916/0e50ba1fb78f4ed4ae066c28110bcfd0.json) | [0, 18] / [0, 18] | below_minimum_size；covers_all_people | 0 |
| large | assortative | 24 | [04ad347ca3e94a3c8a71bdbad7496523](../store/community-experiments/formal1024/04ad347ca3e94a3c8a71bdbad7496523.json) | [0, 24] / [0, 24] | below_minimum_size；covers_all_people | 0 |
| large | balanced | 24 | [a7f8131eb0924bd0844987993c826bea](../store/community-experiments/formal1024/a7f8131eb0924bd0844987993c826bea.json) | [0, 24] / [0, 24] | below_minimum_size；covers_all_people | 0 |

## 18 人獨立對照

輸入：[原始脈絡](inputs/assortative-base.ttl)、[新增音樂興趣](inputs/assortative-with-music.ttl)、[同群互動事件](inputs/assortative-events.json)。

兩份輸入使用同一組 18 個人物 URI、R1–R4 配對、事件、權重及分群設定。新增興趣的人物：000, 003, 006, 009, 012, 015.

E4 距離矩陣一致：True；R1–R4 配對一致：True；兩次重播通過：True。

原始脈絡候選數為 0；新增興趣後為 1。

| 候選人物集合 | 已在初始概念 | 關係屬性 | 屬性涵蓋人數 | 支持配對數 |
| --- | --- | --- | ---: | ---: |
| 000, 003, 006, 009, 012, 015 | True | R1 rca:1:R1 | 18/18 | 62 |
| 000, 003, 006, 009, 012, 015 | True | R2 rca:1:R2 | 18/18 | 62 |
| 000, 003, 006, 009, 012, 015 | True | R3 rca:1:R3 | 18/18 | 63 |
| 000, 003, 006, 009, 012, 015 | True | R4 rca:1:R4 | 18/18 | 62 |
| 000, 003, 006, 009, 012, 015 | True | R1 rca:2:R1 | 18/18 | 178 |
| 000, 003, 006, 009, 012, 015 | True | R2 rca:2:R2 | 18/18 | 178 |
| 000, 003, 006, 009, 012, 015 | True | R3 rca:2:R3 | 18/18 | 182 |
| 000, 003, 006, 009, 012, 015 | True | R4 rca:2:R4 | 18/18 | 178 |

完整 URI、概念、候選來源、配對、矩陣與排除原因見 [comparison.json](comparison.json)。
重跑後的原始 E5 結果見 [baseline-e5-result.json](baseline-e5-result.json)、[with-music-e5-result.json](with-music-e5-result.json)。
