# 第一輪推理對照驗收紀錄

執行日期為 2026-12-05。兩份資料各執行兩種推理模式，並各重跑一次。8 份工作的 `job.json` 和 `result.json` 隨專案保存於 `data/datasets/inference-jobs/`。預設後端可透過 `/api/datasets/{id}/inference-jobs/{job_id}` 查閱工作，附加 `/result` 可取得結果。下表的工作 ID 連到對應的結果檔。

共同 Schema 為 `university-rdfs/1`，SHA-256 `5e2389c05d3821b1ec84b2148fc4f748de3957dee0736ca65ddc145aa9e0e023`。引擎為 OWL-RL `RDFS_Semantics 7.6.2`、RDFLib `7.6.0`，設定為 `axiomatic_triples=true`、`datatype_axioms=true`、`improved_datatypes=false`、`rdfs_closure=true`。外部公理為 `rel:friendOf rdfs:subPropertyOf foaf:knows`，版本記為 `RELATIONSHIP 2010-04-19 publication`。工作紀錄保存 Schema、公理、引擎、完整白名單及模式。自訂模式使用 `shared-participation-v2`。

**2026-12-06 Demo 資料清理。** 為了讓下次 demo 從空資料開始，工作區已清除先前的資料集。下列數值為第一輪執行時的驗收結果。需要重跑本輪推理或多重關係 issue 07、08 的 `0／5／8` 驗收時，請在獨立的測試環境從 Git 提交 `a3eaa5e` 取回原始資料集與對應版本快照。階段權重測試與前端回歸改讀 `backend/tests/fixtures/rdfs-v05/standard-acceptance.ttl`，不再依賴已清理的 `data/datasets/rdfsV05acceptance.ttl`。

## 獨立小案例

資料集 `rdfsV05acceptance`，版本 `b3c9233ca51f10db79aeb9bf2cb50e8a3df762ca492012816868d647b9c35963`，S0 有 10 個三元組。原始 Turtle 與資料集紀錄在提交 `a3eaa5e` 的 `data/datasets/rdfsV05acceptance.ttl`、`data/datasets/rdfsV05acceptance.json`，固定版本在 `data/datasets/versions/rdfsV05acceptance/`；測試用固定副本為 `backend/tests/fixtures/rdfs-v05/standard-acceptance.ttl`。案例刻意省略 A 的 `ex:Student`、T 的 `ex:Teacher` 及課程型別。

**RDFS-T01–T07、T09–T10 對照：**

| 驗收 | 本案例實際結果 |
| --- | --- |
| T01–T03 | Schema 的 `Student`、`Teacher` 子類階層與 `enrolledIn`／`teachesCourse` domain、Course range，讓 S1 得到 A 為 Student、T 為 Teacher、A/B/T 為 Person、Course1 為 Course。手足與親子原始方向各自推出 `bloodRelatedTo` 與上位人物關係。 |
| T04 | S1 沒有共同修課、共同社團、逆向手足或自我配對。A→T 的原始 `rel:friendOf` 保留；已記錄的 `friendOf rdfs:subPropertyOf foaf:knows` 外部公理只另外推出 `foaf:knows`。 |
| T05 | S2 的 R1、R2 各有 A–B 一組雙向事實；R1 證據為 Course1、R2 證據為 Group1。授課者 T 與自我配對均排除。 |
| T06 | 自訂規則新增 4 個方向性三元組；後續 RDFS 再新增 3 個，包含雙向 `sharedParticipationWith` 及 B→A 的 `personRelation`。已在 S1 存在的 A→B `personRelation` 不重計。 |
| T07 | 原始 S0 仍是 10 個三元組。標準模式重跑 S0、S1 等價；自訂模式 S0、S1、S2 皆等價，兩次重跑均有獨立完成紀錄。 |
| T09 | S0→S1 只有人物表 2 格與人物配對表 2 格新增；S1→S2 只有人物配對表 2 格新增。選課為 A/B→Course1、授課為 T→Course1，RDF 成員方向是 Group1→A/B，表格以人物→社團讀取。 |
| T10 | 原始驗證器記錄 20 項發現，其中包含 A 修課缺少 Student 與 T 授課缺少 Teacher；推理結果仍保留原始驗證資料。 |

| 模式 | 原工作 ID | 重跑工作 ID | 圖等價 | 實際結果 |
| --- | --- | --- | --- | --- |
| 僅標準 RDFS | [b0a8a99cc96546b786d5c8c36ba5495a](../../../data/datasets/inference-jobs/rdfsV05acceptance/b0a8a99cc96546b786d5c8c36ba5495a/result.json) | [02c74831407f463a8dbf1c3bdc2142f5](../../../data/datasets/inference-jobs/rdfsV05acceptance/02c74831407f463a8dbf1c3bdc2142f5/result.json) | S0、S1 等價 | S1 新增 464 個完整三元組、15 個領域事實。閉包有 492 個三元組，領域事實共 25 個。 |
| RDFS 加自訂規則 | [bcb533be9d5440ba8fbc432e90705c23](../../../data/datasets/inference-jobs/rdfsV05acceptance/bcb533be9d5440ba8fbc432e90705c23/result.json) | [b983233e7cb04e23809ab8608d4ba1e9](../../../data/datasets/inference-jobs/rdfsV05acceptance/b983233e7cb04e23809ab8608d4ba1e9/result.json) | S0、S1、S2 等價 | S1 同上。S2 新增 7 個完整三元組及 7 個領域事實，其中 4 個由規則新增、3 個由規則後 RDFS 新增。R1、R2 各 1 組。 |

S0→S1 共新增 4 格，其中人物表 2 格、人物配對表 2 格。S1→S2 在人物配對表新增 R1、R2 共 2 格。選課、授課、社團成員、課程及社團格全程維持相同。A–B 的 R4 在 S0 為 0、S1 為 1，原始手足方向列於證據中。

## 固定種子合成資料

資料集 `fe069e7e4b46414b84ce98d72e293aa8`，版本 `d10ece8e2a5658180e5d2532da63a3fe5d3559a92840fc1c11fef73bfc591dcb`，原始圖有 201 個三元組及 201 個領域事實。生成設定包含產生器 `1.5.0`、seed `42`、學生 10、教師 3、重疊人物 1、課程 5、社團 3，好友範圍 0–3、血緣範圍 0–2，以及屬性、關係度數和名稱資源版本與雜湊。固定版本 RDF 與生成設定可從提交 `a3eaa5e` 的 `data/datasets/versions/fe069e7e4b46414b84ce98d72e293aa8/` 取回。

| 模式 | 原工作 ID | 重跑工作 ID | 圖等價 | S1 | S2 |
| --- | --- | --- | --- | --- | --- |
| 僅標準 RDFS | [ffa12993a23542dfa3f56a7016125315](../../../data/datasets/inference-jobs/fe069e7e4b46414b84ce98d72e293aa8/ffa12993a23542dfa3f56a7016125315/result.json) | [05144c2587da465495a849e577841ae4](../../../data/datasets/inference-jobs/fe069e7e4b46414b84ce98d72e293aa8/05144c2587da465495a849e577841ae4/result.json) | S0、S1 等價 | 新增 602 個完整三元組、73 個領域事實。閉包有 821 個三元組，領域事實共 274 個。 | — |
| RDFS 加自訂規則 | [236b0fa8be794ebb9c7974bb80351af5](../../../data/datasets/inference-jobs/fe069e7e4b46414b84ce98d72e293aa8/236b0fa8be794ebb9c7974bb80351af5/result.json) | [1be5b762af734eaf9ba17ae79266e704](../../../data/datasets/inference-jobs/fe069e7e4b46414b84ce98d72e293aa8/1be5b762af734eaf9ba17ae79266e704/result.json) | S0、S1、S2 等價 | 與左列相同。 | 新增 313 個完整三元組及 313 個領域事實，其中自訂規則 132 個，規則後 RDFS 181 個。閉包有 1,134 個三元組，領域事實共 587 個。R1 29 組、R2 37 組。 |

S0→S1 的固定脈絡共 0 格變動，包含學生與教師身分欄。R4 的 11 組血緣在 S0、S1、S2 都成立。S1→S2 只在人物配對表新增 66 格，其中 R1 29 格、R2 37 格。

## T08 與相容性回歸

T08 沿用既有相容性案例：R1／R2／R4 權重為 1／2／5，距離為 1/8；這不列入本輪 S0–S2 事實及格值增量。參考資料為 [`expected-results.json`](../../../backend/tests/fixtures/rdfs-v05/expected-results.json)。

相容性測試涵蓋七類預設關係、篩選、完整結果分頁、歷史規則切換，以及好友與血緣的尚未生成、涵蓋未知、生成零配對、生成失敗和設定保留。

後端 282 項測試、前端 27 項瀏覽器回歸及 production build 均通過。另以開啟 Windows 換行轉換的隔離 Git checkout 讀取 8 份工作與結果，驗證兩份原始資料的版本雜湊，並重新提交 4 次重跑，逐階段核對 RDF 圖等價。

2026-12-11 重跑：全後端 302 項通過、1 項因本機缺少正式頻率實驗產物而跳過（Section 5）；前端 30 項瀏覽器回歸及 production build 通過。Windows 換行轉換的隔離 checkout 驗證未重跑。
