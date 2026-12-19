# 一輪 RCA 縮放後 Apriori 剪枝：六人未剪枝基準與剪枝對照

重跑封存脈絡：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T090355Z-6e108784/context.json"`

執行識別：`20261219T090355Z-6e108784`；建立時間：`2026-12-19T09:03:55.005943+00:00`；整體驗收：通過。

完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，封存脈絡見 [context.json](context.json)，執行清單見 [manifest.json](manifest.json)。

## 封存脈絡

- 脈絡檔：[context.json](context.json)（sha256 `b05cd3517fc12299216ae174d39a290885d0a9a329d88cbbd798daf356281b76`）；執行命令：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning.py`。
- 資料集 `candidateScopeSix`；資料版本 `cbd9bf06c1d049856c01ea9f143e711dd5b0217132e8c0bd4e3f8f2bc38d7b54`；輸入來源 `snapshot_analysis`；推理來源階段 `（無）`（無表示原始快照分析）；推理工作 `（無）`。
- 配對版本 `pairs-v1-df85e32bb581d820b53b6437e18a6a639c3bbaa2db7153ef9e4c3790bcb27400`；初始概念格 `0eb783a65f0d4b43ab78a048a9ae250b`（版本 `cbd9bf06c1d049856c01ea9f143e711dd5b0217132e8c0bd4e3f8f2bc38d7b54`，3 個概念）；縮放規則 `one_round_existential`。
- 正式 E5 基準：執行 `4d99537e7bab4caab107a38fbeaaa2ba`（E4 執行 `5195c9dfc4d0409f8b8688c0504f12cc`；候選範圍對照執行 `20261218T061026Z-71b1f5d3`）；紀錄 [data/experiments/rca-research-comparisons/candidate-scope-comparison/runs/20261218T061026Z-71b1f5d3/records/community-experiments/candidateScopeSix/4d99537e7bab4caab107a38fbeaaa2ba.json](data/experiments/rca-research-comparisons/candidate-scope-comparison/runs/20261218T061026Z-71b1f5d3/records/community-experiments/candidateScopeSix/4d99537e7bab4caab107a38fbeaaa2ba.json)（sha256 `b7d9242f1380f648f2b20c6284e18d8a10fce5af5693ed2a1faad131ad4172ca`）。
- 封存矩陣：6 位人物 × 25 欄（原有屬性 13 欄、關係屬性 12 欄）；距離矩陣 6 人 × 6 人。
- 距離矩陣人物順序：A／B／C／D／E／F；距離門檻 `0.5`；最小群規模 `3`；距離模式 `frequency_weighted_reciprocal_sum_of_type_weights`；權重 `{'R1': 1.0, 'R2': 2.0, 'R3': 3.0, 'R4': 5.0}`。
- 分群演算法版本 `maximal-cliques-v1`；候選內分群版本 `candidate-scoped-maximal-cliques-v1`；分群規則 `candidate_scoped_maximal_cliques_merge_same_members_exclude_strict_subset`。
- 列舉器版本 `close-by-one-v1`；支持度門檻 `3`；封存脈絡剪枝啟用：否；剪枝位置 `none`。
- 執行環境：Python 3.14.6（CPython）、Windows-11-10.0.26300-SP0。

## 未剪枝組：完整未剪枝概念列舉

- 剪枝設定：啟用 否；剪枝位置 `none`；支持度門檻 `3`；列舉器版本 `close-by-one-v1`。
- 分支計數：保留概念 6；走訪分支 6；剪除分支 0。

### 概念列舉

- 概念 0：外延 （空集合）；支持度 0；意涵 `role:Student`、`role:Teacher`、`interest:人工智慧`、`interest:資料科學`、`interest:網路安全`、`interest:音樂`、`interest:攝影`、`interest:運動`、`expertise:人工智慧`、`expertise:資料科學`、`expertise:網路安全`、`expertise:程式設計`、`expertise:數學`、`rca:0:R1`、`rca:0:R2`、`rca:0:R3`、`rca:0:R4`、`rca:1:R1`、`rca:1:R2`、`rca:1:R3`、`rca:1:R4`、`rca:2:R1`、`rca:2:R2`、`rca:2:R3`、`rca:2:R4`。
- 概念 1：外延 C；支持度 1；意涵 `interest:人工智慧`、`rca:1:R3`、`rca:2:R3`、`rca:2:R4`。
- 概念 2：外延 A／B／C；支持度 3；意涵 `interest:人工智慧`、`rca:1:R3`、`rca:2:R3`。
- 概念 3：外延 D／E／F；支持度 3；意涵 `rca:1:R4`、`rca:2:R4`。
- 概念 4：外延 C／D／E／F；支持度 4；意涵 `rca:2:R4`。
- 概念 5：外延 A／B／C／D／E／F；支持度 6；意涵 （無）。

### 候選與候選內分群

- 候選 2：人物 A／B／C；關係屬性 ['rca:1:R3', 'rca:2:R3']；初始概念 [1, 2]；支持配對 6 筆；關係屬性縮小範圍：否。
- 候選 3：人物 D／E／F；關係屬性 ['rca:1:R4', 'rca:2:R4']；初始概念 [1, 2]；支持配對 9 筆；關係屬性縮小範圍：是。
- 候選 4：人物 C／D／E／F；關係屬性 ['rca:2:R4']；初始概念 [2]；支持配對 12 筆；關係屬性縮小範圍：是。
- 最終人物社群 A／B／C；候選來源：A／B／C（候選 2；初始概念 [1, 2]；關係屬性 ['rca:1:R3', 'rca:2:R3']；支持配對 6 筆）。
- 最終人物社群 C／D／E／F；候選來源：C／D／E／F（候選 4；初始概念 [2]；關係屬性 ['rca:2:R4']；支持配對 12 筆）。
- 重疊成員：C。

## 剪枝組：列舉期間剪枝

- 剪枝設定：啟用 是；剪枝位置 `during_enumeration`；支持度門檻 `3`；列舉器版本 `close-by-one-v1`。
- 分支計數：保留概念 4；走訪分支 6；剪除分支 2。

### 概念列舉

- 概念 0：外延 A／B／C；支持度 3；意涵 `interest:人工智慧`、`rca:1:R3`、`rca:2:R3`。
- 概念 1：外延 D／E／F；支持度 3；意涵 `rca:1:R4`、`rca:2:R4`。
- 概念 2：外延 C／D／E／F；支持度 4；意涵 `rca:2:R4`。
- 概念 3：外延 A／B／C／D／E／F；支持度 6；意涵 （無）。

### 實際剪除分支

- 剪除 1：屬性組合 `role:Student`、`role:Teacher`、`interest:人工智慧`、`interest:資料科學`、`interest:網路安全`、`interest:音樂`、`interest:攝影`、`interest:運動`、`expertise:人工智慧`、`expertise:資料科學`、`expertise:網路安全`、`expertise:程式設計`、`expertise:數學`、`rca:0:R1`、`rca:0:R2`、`rca:0:R3`、`rca:0:R4`、`rca:1:R1`、`rca:1:R2`、`rca:1:R3`、`rca:1:R4`、`rca:2:R1`、`rca:2:R2`、`rca:2:R3`、`rca:2:R4`；外延 （空集合）；支持度 0；門檻 3；對應未剪枝概念 0。
- 剪除 2：屬性組合 `interest:人工智慧`、`rca:1:R3`、`rca:2:R3`、`rca:2:R4`；外延 C；支持度 1；門檻 3；對應未剪枝概念 1。

### 候選與候選內分群

- 候選 0：人物 A／B／C；關係屬性 ['rca:1:R3', 'rca:2:R3']；初始概念 [1, 2]；支持配對 6 筆；關係屬性縮小範圍：否。
- 候選 1：人物 D／E／F；關係屬性 ['rca:1:R4', 'rca:2:R4']；初始概念 [1, 2]；支持配對 9 筆；關係屬性縮小範圍：是。
- 候選 2：人物 C／D／E／F；關係屬性 ['rca:2:R4']；初始概念 [2]；支持配對 12 筆；關係屬性縮小範圍：是。
- 最終人物社群 A／B／C；候選來源：A／B／C（候選 0；初始概念 [1, 2]；關係屬性 ['rca:1:R3', 'rca:2:R3']；支持配對 6 筆）。
- 最終人物社群 C／D／E／F；候選來源：C／D／E／F（候選 2；初始概念 [2]；關係屬性 ['rca:2:R4']；支持配對 12 筆）。
- 重疊成員：C。

## 兩組一致性核對與驗收

- 共用封存脈絡 `b05cd3517fc12299216ae174d39a290885d0a9a329d88cbbd798daf356281b76`；矩陣 sha256 `01ebdd2d31e7cab29c1fcb08a6a09c6363e6390f0e98bdf33ea2a07fe0e0a595`；距離矩陣 sha256 `1b2e2834dcdeb1459e2e37053f2238b5f38c176116f0b79ffdbc7782ec0a9136`；推理來源階段 `（無）`。
- 共用設定：支持度門檻／最小群規模 `3`；距離門檻 `0.5`；候選內分群版本 `candidate-scoped-maximal-cliques-v1`；剪枝組位置 `during_enumeration`。
- 兩組達門檻概念、候選、社群與來源比對：全部通過（38 項）。
- 剪枝組正式 E5 基準比對（達門檻概念與候選）：全部通過（11 項）。
- 正式 E5 基準未剪枝：是；未剪枝組比對檢查：全部通過（11 項）。
- 整體驗收：通過；全部通過（71 項）。
- 另存重跑命令：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T090355Z-6e108784/context.json"`。
