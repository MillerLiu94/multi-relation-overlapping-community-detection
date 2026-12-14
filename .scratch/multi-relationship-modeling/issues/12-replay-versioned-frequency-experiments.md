# 12: 以固定事件版本保存及重跑正式頻率實驗

**What to build:** 讓研究者在既有 E4、E5 正式頻率實驗中引用指定事件資料版本及觀察子區間，保存實際使用的輸入，並從原有紀錄重跑。E4／E5 的正式比較定義見 [Sec5 E1–E5](../../overlapping-community-detection/spec.md#e1e5-正式比較)。

**Blocked by:** 11｜指定事件版本與觀察子區間查詢距離

**Status:** ready-for-human

- [x] 正式實驗選用與分析相同 RDF 快照的確切事件資料版本，保存版本、實際觀察起訖、關係類型、權重版本及涵蓋判讀依據。E5 與其對照 E4 共用該次選定的資料和距離結果。
- [x] 在選定期間及類型內，事件配對的關係若仍未知或已確認不成立，正式實驗標示「資料不足」，回報事件識別碼、人物配對、關係類型及配對判讀。此判定只代表正式實驗無效，不改變距離查詢對該配對的 ∞ 或可計算結果。研究者可取回原始事件供核對，並在修正資料或調整分析範圍後重跑。範圍外的事件不觸發這項判定。
- [x] 用同一 RDF 快照驗收「同群通常互動較多」與「同群和跨群頻率接近」兩種已發布情境。固定事件版本及觀察期間，只更換權重時，核對兩次使用相同互動事件及頻率。
- [x] 更正事件並另建版本後，從已保存的 E4、E5 紀錄重跑，核對仍使用原事件版本及原起訖日期，並重現原本的頻率與距離結果。若引用版本已不存在或與資料快照不相容，清楚回報原因。
- [x] 既有保存內嵌事件的實驗紀錄可查閱及重跑。以 HTTP/JSON 驗收原有紀錄及引用事件版本的新紀錄。此為既有資料的回歸驗收，不新增分析語意。

## Comments

2026-12-06 驗收複核：

- API 測試以 `aecommunity` 自建兩種情境，已核對發布及切換權重時的頻率重用。待用先前正式實驗登錄的兩份既有情境資料完成同一快照的驗收。 [新版 API 測試](../../../backend/tests/test_versioned_frequency_experiments_api.py) · [既有實驗清單](../../../data/experiments/overlapping-community-detection/formal-runs/manifest.json)
- 取一筆封存的內嵌事件 E4 及一筆 E5 透過 HTTP 重跑，兩筆均回傳 `201`。新版在 E4 的 `results` 及 E5 的 `e4_results` 新增 `event_relationship_issues: []`，因此未通過既有驗收工具的完整 JSON 比對。待複驗舊紀錄與重跑輸出一致。 [重跑驗收工具](../../../backend/experiments/run_formal_experiments.py)
- 2026-12-14 修正：重跑舊紀錄時保留原結果 schema，不新增 `event_relationship_issues`；新增舊紀錄重跑回歸測試。
- 2026-12-14 驗收：以正式 artifacts 的 small／medium／large 兩份情境發布事件版本，固定版本與期間只切換權重，核對頻率與事件數一致。 [回歸測試](../../../backend/tests/test_formal_frequency_weight_reuse.py)
