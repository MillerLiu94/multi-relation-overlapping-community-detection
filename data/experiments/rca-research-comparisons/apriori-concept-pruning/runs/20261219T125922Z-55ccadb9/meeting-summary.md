# 一輪 RCA 縮放後 Apriori 剪枝：10 對交替量測重跑

重跑封存脈絡：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning_timing.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T125922Z-55ccadb9/context.json"`

執行識別：`20261219T125922Z-55ccadb9`；建立時間：`2026-12-19T12:59:22.863836+00:00`；整體驗收：通過。

完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，封存脈絡見 [context.json](context.json)，剪枝紀錄見 [pruning-records.json](pruning-records.json)，執行清單見 [manifest.json](manifest.json)。

## 封存輸入、版本與報告參照

- 封存脈絡：[context.json](context.json)（sha256 `8045f3923e717205c3ce0da28e3a1e85e1e05934474ec86d598c5577b46d8398`）；計時輸入 `benchmarkNineFour`（資料集 `aprioriPruningBenchmark`；資料版本 `7264ff6327485661f4eb633bde964da43d7c465dba79b07d58b8b5c86eecf8a6`）。
- 未剪枝結果：[data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T115148Z-500da225/result.json](../20261219T115148Z-500da225/result.json)（sha256 `d9e0f9395ab1b87ddc97fb68befb321cae16f5daab638eaccdb241aec63646b9`）。
- 剪枝紀錄：[pruning-records.json](pruning-records.json)（sha256 `6f182915123440f5bf7236dd2aac73233a9e678b5b0c38b7e99047aff4d612ef`）。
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
| 概念生成 | 3.192 | 2.295 | 3.394 | 1.099 |
| 候選篩選 | 0.779 | 0.490 | 1.027 | 0.537 |
| 分群 | -0.002 | -0.495 | 0.188 | 0.683 |
| 三階段合計 | 3.249 | 2.038 | 3.775 | 1.738 |

## 逐次量測（毫秒）

| 對次 | 執行順序 | 組別 | 概念生成 | 候選篩選 | 分群 | 合計 | 保留概念 | 走訪分支 | 剪除分支 |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `unpruned→pruned` | 未剪枝組 | 10.299 | 3.185 | 2.314 | 15.797 | 106 | 106 | 0 |
| 1 | `unpruned→pruned` | 剪枝組 | 7.423 | 2.302 | 2.548 | 12.272 | 67 | 101 | 34 |
| 2 | `pruned→unpruned` | 剪枝組 | 7.766 | 2.237 | 2.282 | 12.284 | 67 | 101 | 34 |
| 2 | `pruned→unpruned` | 未剪枝組 | 12.499 | 3.289 | 2.508 | 18.296 | 106 | 106 | 0 |
| 3 | `unpruned→pruned` | 未剪枝組 | 10.983 | 3.137 | 2.365 | 16.485 | 106 | 106 | 0 |
| 3 | `unpruned→pruned` | 剪枝組 | 7.690 | 8.414 | 2.293 | 18.396 | 67 | 101 | 34 |
| 4 | `pruned→unpruned` | 剪枝組 | 7.593 | 2.171 | 2.939 | 12.703 | 67 | 101 | 34 |
| 4 | `pruned→unpruned` | 未剪枝組 | 10.684 | 3.124 | 2.356 | 16.165 | 106 | 106 | 0 |
| 5 | `unpruned→pruned` | 未剪枝組 | 10.403 | 3.029 | 3.300 | 16.732 | 106 | 106 | 0 |
| 5 | `unpruned→pruned` | 剪枝組 | 10.016 | 2.361 | 2.536 | 14.913 | 67 | 101 | 34 |
| 6 | `pruned→unpruned` | 剪枝組 | 7.876 | 2.302 | 2.314 | 12.492 | 67 | 101 | 34 |
| 6 | `pruned→unpruned` | 未剪枝組 | 13.151 | 6.123 | 4.672 | 23.947 | 106 | 106 | 0 |
| 7 | `unpruned→pruned` | 未剪枝組 | 11.431 | 3.203 | 2.328 | 16.961 | 106 | 106 | 0 |
| 7 | `unpruned→pruned` | 剪枝組 | 8.103 | 2.892 | 3.700 | 14.696 | 67 | 101 | 34 |
| 8 | `pruned→unpruned` | 剪枝組 | 14.033 | 3.251 | 4.208 | 21.492 | 67 | 101 | 34 |
| 8 | `pruned→unpruned` | 未剪枝組 | 16.134 | 5.398 | 2.997 | 24.529 | 106 | 106 | 0 |
| 9 | `unpruned→pruned` | 未剪枝組 | 11.655 | 3.307 | 2.406 | 17.369 | 106 | 106 | 0 |
| 9 | `unpruned→pruned` | 剪枝組 | 8.239 | 2.876 | 2.395 | 13.510 | 67 | 101 | 34 |
| 10 | `pruned→unpruned` | 剪枝組 | 9.091 | 2.462 | 2.304 | 13.857 | 67 | 101 | 34 |
| 10 | `pruned→unpruned` | 未剪枝組 | 10.391 | 3.137 | 2.289 | 15.818 | 106 | 106 | 0 |

## 核對與驗收

- 兩組達門檻概念、候選、社群、重疊成員與來源比對：全部通過（26 項）。
- 與封存未剪枝結果及分支計數比對：全部通過（29 項）。
- 重跑比對（來源執行 `20261219T125917Z-0d0f58d9`；來源脈絡 `8045f3923e717205c3ce0da28e3a1e85e1e05934474ec86d598c5577b46d8398`）：全部通過（27 項）。
- 整體驗收：通過；全部通過（125 項）。
- 另存重跑命令：`".venv/Scripts/python.exe" backend/experiments/run_apriori_pruning_timing.py --context "data/experiments/rca-research-comparisons/apriori-concept-pruning/runs/20261219T125922Z-55ccadb9/context.json"`。
