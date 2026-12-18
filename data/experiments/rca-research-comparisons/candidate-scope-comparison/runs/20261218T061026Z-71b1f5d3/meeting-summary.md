# RCA 候選範圍對照與正式 E5 回歸

重跑：`python backend/experiments/run_candidate_scope_comparison.py`

執行識別：`20261218T061026Z-71b1f5d3`；建立時間：`2026-12-18T06:10:26.784694+00:00`；整體驗收：通過。

完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，執行清單見 [manifest.json](manifest.json)。

## 對照規則

- 基準組：正式 E5 全部合格候選。
- 研究組：僅保留 relation_attributes_narrowed 為 true 的候選。
- 範圍診斷：比較符合原有人物屬性的集合與完整外延；無原有屬性時以全體人物為基準，完整外延為真子集才判為縮小。
- 分群：兩組共用同一份 E4 距離矩陣、門檻、最小群規模、候選內極大團、同群去重及嚴格子集排除規則。

## 五人案例：候選範圍對照

- 輸入：[inputs/candidateScopeFive.ttl](inputs/candidateScopeFive.ttl)（sha256 `6caaa49315e50bd48086ba434fe5eebed562e67a4b3d4e7c3718cab26dc92494`）、[inputs/candidateScopeFive.json](inputs/candidateScopeFive.json)；資料版本 `6caaa49315e50bd48086ba434fe5eebed562e67a4b3d4e7c3718cab26dc92494`。
- 正式 E5 紀錄：`records/community-experiments/candidateScopeFive/afddb10afb1043d3bd131556d998e1d1.json`；重跑紀錄：`records/community-experiments/candidateScopeFive/2fe4006e9a8f489fa7cee690ce89687f.json`；初始概念格：`965bc3b5e90c4e2eacd4386d5930c3d8`。

### 候選與研究組排除

| 候選人物 | 關係屬性縮小範圍 | 研究組 | 排除原因 |
| --- | --- | --- | --- |
| P／Q／R | false | 排除 | relation_attributes_not_narrowed |
| P／Q／R／S | true | 保留 | — |

### 最終人物社群與重疊成員

門檻 `0.5`、最小群規模 `3`（兩組共用同一份距離矩陣）：
- 基準組社群：（空）；重疊成員：（空）。
- 研究組社群：（空）；重疊成員：（空）。
- 社群相同：true；重疊成員相同：true。
- 移除候選的來源差異：P／Q／R：候選 `4`；初始概念 [1, 2]；關係屬性 ['rca:1:R3', 'rca:2:R3']；支持配對 5 筆。

### 正式 E5 回歸

建立、查回及重跑檢查：通過（建立 `True`、查回相同 `True`、重跑結果相同 `True`）。
- P／Q／R：eligible=true，relation_attributes_narrowed=false，來源欄位完整=true。
- P／Q／R／S：eligible=true，relation_attributes_narrowed=true，來源欄位完整=true。

## 六人案例：候選範圍對照

- 輸入：[inputs/candidateScopeSix.ttl](inputs/candidateScopeSix.ttl)（sha256 `cbd9bf06c1d049856c01ea9f143e711dd5b0217132e8c0bd4e3f8f2bc38d7b54`）、[inputs/candidateScopeSix.json](inputs/candidateScopeSix.json)；資料版本 `cbd9bf06c1d049856c01ea9f143e711dd5b0217132e8c0bd4e3f8f2bc38d7b54`。
- 正式 E5 紀錄：`records/community-experiments/candidateScopeSix/4d99537e7bab4caab107a38fbeaaa2ba.json`；重跑紀錄：`records/community-experiments/candidateScopeSix/a003271f0c9d42b7a2d2ab1c866dab0a.json`；初始概念格：`0eb783a65f0d4b43ab78a048a9ae250b`。

### 候選與研究組排除

| 候選人物 | 關係屬性縮小範圍 | 研究組 | 排除原因 |
| --- | --- | --- | --- |
| A／B／C | false | 排除 | relation_attributes_not_narrowed |
| D／E／F | true | 保留 | — |
| C／D／E／F | true | 保留 | — |

### 最終人物社群與重疊成員

門檻 `0.5`、最小群規模 `3`（兩組共用同一份距離矩陣）：
- 基準組社群：A／B／C（來源 2）；C／D／E／F（來源 4）；重疊成員：C。
- 研究組社群：C／D／E／F（來源 4）；重疊成員：（空）。
- 社群相同：false；重疊成員相同：false。
- 基準組移除的社群：A／B／C（來源 2）。
- 移除候選的來源差異：A／B／C：候選 `2`；初始概念 [1, 2]；關係屬性 ['rca:1:R3', 'rca:2:R3']；支持配對 6 筆。

### 正式 E5 回歸

建立、查回及重跑檢查：通過（建立 `True`、查回相同 `True`、重跑結果相同 `True`）。
- A／B／C：eligible=true，relation_attributes_narrowed=false，來源欄位完整=true。
- C／D／E／F：eligible=true，relation_attributes_narrowed=true，來源欄位完整=true。
