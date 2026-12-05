# 第一輪推理對照驗收紀錄

執行日期：2026-12-05。所有工作均由 `/api/datasets/{id}/inference-jobs` 送出，再透過工作與 `/result` 查詢介面讀回。每個重跑都有獨立工作紀錄；下表的結果位置保存於 `data/datasets/inference-jobs/`。

共同 Schema 為 `university-rdfs/1`，SHA-256 `5e2389c05d3821b1ec84b2148fc4f748de3957dee0736ca65ddc145aa9e0e023`。引擎為 OWL-RL `RDFS_Semantics 7.6.2`、RDFLib `7.6.0`；設定為 `axiomatic_triples=true`、`datatype_axioms=true`、`improved_datatypes=false`、`rdfs_closure=true`。外部公理為 `rel:friendOf rdfs:subPropertyOf foaf:knows`，版本記為 `RELATIONSHIP 2010-04-19 publication`。工作紀錄保存 Schema、公理、引擎、完整白名單及模式。

## 獨立小案例

資料集 `rdfsV05acceptance`，版本 `b3c9233ca51f10db79aeb9bf2cb50e8a3df762ca492012816868d647b9c35963`，S0 有 10 個三元組。[原始 Turtle](../../../data/datasets/rdfsV05acceptance.ttl)、[資料集紀錄](../../../data/datasets/rdfsV05acceptance.json)及[固定版本](../../../data/datasets/versions/rdfsV05acceptance/b3c9233ca51f10db79aeb9bf2cb50e8a3df762ca492012816868d647b9c35963.ttl)可查閱。案例刻意省略 A 的 `ex:Student`、T 的 `ex:Teacher` 及課程型別。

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
| 僅標準 RDFS | `21073eefb8b7438cb1b53368dc26c09c` | `0d45b9ef52164386af26cd56c6b8a7df` | S0、S1 等價 | S1 新增 464 個完整三元組、15 個領域事實；閉包 492 個三元組、領域事實共 25 個。 |
| RDFS 加自訂規則 | `b1fea2798d9f4c5cae23ff170e3d33f8` | `79f486b26e6946a6853cfd401a3977c3` | S0、S1、S2 等價 | S1 同上；S2 新增 7 個完整三元組及 7 個領域事實，其中 4 個由規則新增、3 個由規則後 RDFS 新增。R1、R2 各 1 組。 |

S2 的 R1 為 A–B，證據是 Course1；R2 也是 A–B，證據是 Group1。只授課的 T 不在配對內。固定脈絡的 S0→S1 有 2 格新增：人物格 2 格、人物配對格 2 格；選課、授課、社團成員、課程及社團格均無變動。S1→S2 只在配對表新增 R1、R2 共 2 格。A–B 的 R4 在 S0 為 0、S1 為 1；原始手足方向仍列在證據中。

## 固定種子合成資料

資料集 `fe069e7e4b46414b84ce98d72e293aa8`，版本 `d10ece8e2a5658180e5d2532da63a3fe5d3559a92840fc1c11fef73bfc591dcb`。[資料集紀錄](../../../data/datasets/fe069e7e4b46414b84ce98d72e293aa8.json)保存完整生成設定：產生器 `1.5.0`、seed `42`、學生 10、教師 3、重疊人物 1、課程 5、社團 3，好友範圍 0–3、血緣範圍 0–2，以及屬性、關係度數和名稱資源版本與雜湊。原始圖有 201 個三元組及 201 個領域事實。

| 模式 | 原工作 ID | 重跑工作 ID | 圖等價 | S1 | S2 |
| --- | --- | --- | --- | --- | --- |
| 僅標準 RDFS | `3d385174abb94756b59aea28a2c45ec9` | `013d565c614f448ba52cca5b44dd9619` | S0、S1 等價 | 新增 602 個完整三元組、73 個領域事實；閉包 821 個三元組，領域事實共 274 個。 | — |
| RDFS 加自訂規則 | `528d3728f723460faaa690511c89b9a6` | `47a32579aaf1497eb2c00a89e0fa610d` | S0、S1、S2 等價 | 與左列相同。 | 新增 313 個完整三元組及 313 個領域事實；其中自訂規則 132 個，規則後 RDFS 181 個。閉包 1,134 個三元組、領域事實共 587 個。R1 29 組、R2 37 組。 |

固定欄位的 S0→S1 變動只有人物配對脈絡增加 11 格；S1→S2 只有人物配對脈絡增加 66 格，其他五張原有脈絡及人物屬性格皆無變動。學生與教師身分欄在 S1 也各為零變動，按實際結果記錄。

## T08 與相容性回歸

T08 沿用既有相容性案例：R1／R2／R4 權重為 1／2／5，距離為 1/8；這不列入本輪 S0–S2 事實及格值增量。參考資料為 [`expected-results.json`](../../../backend/tests/fixtures/rdfs-v05/expected-results.json)。

本輪回歸使用既有關係圖、完整結果分頁、歷史規則、好友／血緣生成測試，確認七類預設關係、篩選與完整結果入口仍可用；也確認未生成、涵蓋未知、成功生成零配對及生成失敗原因／設定保留的既有判讀。後端完整測試 277 項通過，前端 production build 成功。完整瀏覽器回歸 28 項中 26 項通過（包含重跑測試）；兩項失敗在未修改的測試：`custom-inference.spec.js` 嚴格模式命中兩個 `status`，`presentation.spec.js` 預期 2,300 個節點、實際 20 個。

## Code review

- Standards：沒有文件規範違反；所有變更的程式碼檔均不超過 200 行。審查提出一項判斷性風格疑慮：`inference_jobs.replay` 是轉呼叫 `inference_replay.replay_completed` 的薄代理；保留它作為推理工作服務入口。
- Spec：未發現缺少或部分實作的需求，也未發現超出 issue 14／15 範圍或看起來錯誤的行為。