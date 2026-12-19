# 一輪 RCA 縮放後 Apriori 剪枝：10 對交替量測

重跑封存脈絡：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning_timing.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T125917Z-0d0f58d9/context.json"`

執行識別：`20261219T125917Z-0d0f58d9`；建立時間：`2026-12-19T12:59:17.656701+00:00`；整體驗收：通過。

完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，封存脈絡見 [context.json](context.json)，剪枝紀錄見 [pruning-records.json](pruning-records.json)，執行清單見 [manifest.json](manifest.json)。

## 封存輸入、版本與報告參照

- 封存脈絡：[context.json](context.json)（sha256 `8045f3923e717205c3ce0da28e3a1e85e1e05934474ec86d598c5577b46d8398`）；計時輸入 `benchmarkNineFour`（資料集 `aprioriPruningBenchmark`；資料版本 `7264ff6327485661f4eb633bde964da43d7c465dba79b07d58b8b5c86eecf8a6`）。
- 未剪枝結果：[data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T115148Z-500da225/result.json](../20261219T115148Z-500da225/result.json)（sha256 `d9e0f9395ab1b87ddc97fb68befb321cae16f5daab638eaccdb241aec63646b9`）。
- 剪枝紀錄：[pruning-records.json](pruning-records.json)（sha256 `dd647f04f5fe84147923fcee6c29fe763dace1a64b92f2a2d8069a7fbdefe46c`）。
- 列舉器版本 `close-by-one-v1`；候選內分群版本 `candidate-scoped-maximal-cliques-v1`；分群規則 `candidate_scoped_maximal_cliques_merge_same_members_exclude_strict_subset`；分群演算法版本 `maximal-cliques-v1`。
- 執行環境：Python 3.14.6（CPython）、Windows-11-10.0.26300-SP0。

## 量測流程與分支計數

- 兩組共用同一封存脈絡、距離矩陣與分群設定；每組各暖機 1 次（共 2 次暖機執行），再執行 10 對有效量測。相鄰兩對由不同組先執行，逐對執行順序見「逐次量測」。
- 資料載入、正確性核對與報告寫檔在計時區間之外；成對耗時差為未剪枝減剪枝（`unpruned_minus_pruned`，單位為秒，正值表示剪枝較快）；四分位距採線性內插四分位數。
- 未剪枝組分支計數：保留概念 106；走訪分支 106；剪除分支 0。
- 剪枝組分支計數：保留概念 67；走訪分支 101；剪除分支 34。

## 統計摘要（成對耗時差，毫秒）

| 階段 | 中位數 | Q1 | Q3 | 四分位距 |
| --- | ---: | ---: | ---: | ---: |
| 概念生成 | 3.450 | 2.860 | 4.435 | 1.575 |
| 候選篩選 | 0.931 | 0.793 | 1.076 | 0.283 |
| 分群 | 0.052 | -0.068 | 0.435 | 0.503 |
| 三階段合計 | 4.463 | 3.270 | 5.552 | 2.283 |

## 逐次量測（毫秒）

| 對次 | 執行順序 | 組別 | 概念生成 | 候選篩選 | 分群 | 合計 | 保留概念 | 走訪分支 | 剪除分支 |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `unpruned→pruned` | 未剪枝組 | 10.814 | 3.038 | 2.585 | 16.437 | 106 | 106 | 0 |
| 1 | `unpruned→pruned` | 剪枝組 | 9.336 | 2.185 | 2.231 | 13.753 | 67 | 101 | 34 |
| 2 | `pruned→unpruned` | 剪枝組 | 8.253 | 2.223 | 2.255 | 12.731 | 67 | 101 | 34 |
| 2 | `pruned→unpruned` | 未剪枝組 | 10.592 | 2.996 | 2.208 | 15.795 | 106 | 106 | 0 |
| 3 | `unpruned→pruned` | 未剪枝組 | 10.469 | 3.017 | 3.173 | 16.659 | 106 | 106 | 0 |
| 3 | `unpruned→pruned` | 剪枝組 | 7.654 | 2.247 | 2.195 | 12.095 | 67 | 101 | 34 |
| 4 | `pruned→unpruned` | 剪枝組 | 7.528 | 8.613 | 3.697 | 19.839 | 67 | 101 | 34 |
| 4 | `pruned→unpruned` | 未剪枝組 | 12.298 | 3.936 | 2.674 | 18.908 | 106 | 106 | 0 |
| 5 | `unpruned→pruned` | 未剪枝組 | 13.818 | 3.640 | 2.506 | 19.963 | 106 | 106 | 0 |
| 5 | `unpruned→pruned` | 剪枝組 | 10.364 | 2.737 | 2.501 | 15.602 | 67 | 101 | 34 |
| 6 | `pruned→unpruned` | 剪枝組 | 8.335 | 2.395 | 2.611 | 13.341 | 67 | 101 | 34 |
| 6 | `pruned→unpruned` | 未剪枝組 | 11.328 | 3.567 | 3.073 | 17.968 | 106 | 106 | 0 |
| 7 | `unpruned→pruned` | 未剪枝組 | 11.967 | 3.505 | 2.568 | 18.040 | 106 | 106 | 0 |
| 7 | `unpruned→pruned` | 剪枝組 | 8.521 | 2.452 | 3.180 | 14.154 | 67 | 101 | 34 |
| 8 | `pruned→unpruned` | 剪枝組 | 10.131 | 2.603 | 2.564 | 15.299 | 67 | 101 | 34 |
| 8 | `pruned→unpruned` | 未剪枝組 | 17.347 | 3.563 | 2.490 | 23.400 | 106 | 106 | 0 |
| 9 | `unpruned→pruned` | 未剪枝組 | 12.622 | 3.614 | 2.559 | 18.795 | 106 | 106 | 0 |
| 9 | `unpruned→pruned` | 剪枝組 | 8.085 | 2.335 | 2.460 | 12.880 | 67 | 101 | 34 |
| 10 | `pruned→unpruned` | 剪枝組 | 8.028 | 2.346 | 2.348 | 12.722 | 67 | 101 | 34 |
| 10 | `pruned→unpruned` | 未剪枝組 | 12.157 | 3.429 | 2.997 | 18.583 | 106 | 106 | 0 |

## 核對與驗收

- 兩組達門檻概念、候選、社群、重疊成員與來源比對：全部通過（26 項）。
- 與封存未剪枝結果及分支計數比對：全部通過（29 項）。
- 整體驗收：通過；全部通過（94 項）。
- 另存重跑命令：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning_timing.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T125917Z-0d0f58d9/context.json"`。
