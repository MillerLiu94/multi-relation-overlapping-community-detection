# Section 1｜資料集與資料產生器（v0.5 訪談整合版）

> 原始來源：多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄(1).md
> 原始版本：v0.5（2026-12-02）｜獨立開發參考文件

> 整合日期：2026-12-03。依 [Section 1 訪談 Q1–Q7](../.scratch/dataset-generator/discussion.md) 更新交付規格，保留原會議意見、仍適用的資料模型與下游驗收參考。各節的原文來源標示用於追溯。工程實作與驗收條件另見 [開發規格](../.scratch/dataset-generator/spec.md)。

## 本版交付範圍

本節交付可重現的原始 RDF、可追溯的版本交接，以及兩組獨立驗收資料。下表列出各模組的責任。

| 項目 | 交付或介接內容 | 負責範圍 |
| --- | --- | --- |
| 原始資料 | 合成命名、屬性數量設定、原始 RDF 快照與生成設定的保存和重現 | 本節 |
| 版本交接 | 每次記錄資料集 ID、原始 RDF 快照版本與當次指定的 Schema 版本。推理結果回指所用輸入 | 本節定義交接條件，推理模組保存執行與結果紀錄 |
| 驗收資料 | 沿用五人重疊社群案例，另提供刻意省略型別的 RDFS 案例、固定驗收用 Schema 與逐階段預期結果 | 本節提供資料與預期結果，各模組驗證自己的行為 |
| Schema 與推理 | 選定正式 Schema，處理標準閉包、自訂規則、推理結果保存與瀏覽 | Ontology／推理模組 |
| 脈絡表與實驗 | 切換分析來源、固定比較物件與欄位、執行 FCA／RCA、距離、分群與實驗 | 脈絡表及分析模組 |

RDFS-01–05 保留為跨模組介接參考。正式合成資料依既有生成規則宣告型別。省略型別的做法只用於獨立驗收案例。

## 目錄

- [1. 教授會議意見與資料產生器調整](#dataset-1)
- [2. 目前資料集與資料產生器功能](#dataset-2)
    - [2.1. 現有資料結構](#dataset-2-1)
    - [2.2. 現有功能與本版交接項目](#dataset-2-2)
    - [2.3. 現有 Ontology 與自訂關係規格（已確認）](#dataset-2-3)
    - [2.4. 正式合成資料的命名與屬性設定](#dataset-2-4)
- [3. 多重關係資料生成與推導](#dataset-3)
    - [3.1. 初期關係類型與權重](#dataset-3-1)
    - [3.2. Ontology 詞彙、語意分類與關係階層](#dataset-3-2)
    - [3.3. RDF／RDFS 表示與關係推導](#dataset-3-3)
    - [3.4. 對資料產生器、RDF 與 RCA 的影響](#dataset-3-4)
    - [3.5. 標準 RDFS 推理與自訂關係推導（新增）](#dataset-3-5)
- [4. RDF 資料與 Context 擴充](#dataset-4)
    - [4.1. 本體重用與擴充的後續規劃](#dataset-4-1)
    - [4.2. 驗收用 RDFS Schema 與正式推理範圍](#dataset-4-2)
    - [4.3. 版本交接、資料保存與來源追蹤](#dataset-4-3)
    - [4.4. 推理資料與 Formal Context／Relational Context 整合（新增）](#dataset-4-4)
- [5. 關係權重與互動頻率資料設定](#dataset-5)
    - [5.1. 權重設定方式](#dataset-5-1)
    - [5.2. 關係資料與頻率定義](#dataset-5-2)
- [6. 研究測試資料集](#dataset-6)
    - [6.1. 小型資料集](#dataset-6-1)
    - [6.2. 距離矩陣（測試案例參考）](#dataset-6-2)
    - [6.3. 初步分群方法與預期結果（測試案例參考）](#dataset-6-3)
    - [6.4. 獨立 RDFS 驗收資料與預期結果](#dataset-6-4)
- [7. 資料驗證與實驗重現](#dataset-7)
    - [7.1. 比較設計與控制變因](#dataset-7-1)
    - [7.2. 評估方向（待確認）](#dataset-7-2)
    - [7.3. RDFS 推理的獨立對照實驗（新增，待確認）](#dataset-7-3)
- [8. Section 1 交付與跨模組驗收](#dataset-8)
- [9. 下次會議交付清單與行動項目](#dataset-9)
    - [9.1. 本文件已準備的討論材料](#dataset-9-1)
    - [9.2. 待完成或確認事項](#dataset-9-2)
    - [9.3. 下次與教授討論的核心問題](#dataset-9-3)

---

<a id="dataset-1"></a>

## 1. 教授會議意見與資料產生器調整

> 原文來源：v0.5 原第 3 章（相關表列及備註）。

| 項目 | 教授會議意見 | 本版處理 | 逐字稿時間 |
| --- | --- | --- | --- |
| 屬性生成 | 避免選取數量過高或過低 | 各欄位各自設定數量範圍，見第 2.4 節 | 00:00:00–00:00:20 |
| 課程及社團 | 建議使用真實名稱以提高報告說服力 | 依本輪確認，允許合理的虛構名稱並維持屬性對應、同類唯一與可重現 | 00:01:22–00:02:00 |
| 關係權重 | 不同關係應具有不同權重，納入論文及結案報告 | 定義關係語意及權重設定方式 | 00:03:19–00:05:39 |
| 關係分類 | 舉例同學、同事、好友及不同血緣、親屬關係 | 探索以 Ontology 表達關係語意與階層（研究者延伸建議） | 00:04:33–00:05:39；00:07:11–00:08:03 |
| 重疊分群 | 展示二至三個具有重疊成員的社群 | 建立小型資料集及分群示例 | 00:11:02–00:11:50 |

本版以合成人物、屬性配置及關係為基礎。是否額外引入真實關係資料集，仍是研究設計議題。

<a id="dataset-2"></a>

## 2. 目前資料集與資料產生器功能

<a id="dataset-2-1"></a>

### 2.1. 現有資料結構

> 原文來源：v0.5 原第 2.1 節（完整正文）。

| 實體 | 主要屬性 |
| --- | --- |
| 人物 | 學生／教師身分、興趣、專長 |
| 課程 | 領域、難度、教學型態 |
| 社團 | 類型、主題、活動特徵 |

人物可同時具有學生及教師身分。現有關係包括學生修習課程、教師教授課程及人物參與社團。

| 類型 | 脈絡名稱 | 表格內容 |
| --- | --- | --- |
| Formal Context | 人物 | 人物 × 人物屬性 |
| Formal Context | 課程 | 課程 × 課程屬性 |
| Formal Context | 社團 | 社團 × 社團屬性 |
| Relational Context | 修課 | 人物 × 課程（修習） |
| Relational Context | 授課 | 人物 × 課程（教授） |
| Relational Context | 參與社團 | 人物 × 社團（參與） |

現有 RDF 重用 `foaf:Person`、`foaf:Group`、`aiiso:Course` 與 `foaf:member`，並採自訂身分詞彙 `ex:Student`、`ex:Teacher`，以及自訂關係 `ex:enrolledIn`、`ex:teachesCourse`。社群成員關係在 RDF 中由社群指向人物，於關係脈絡表中轉換為人物指向社群。完整對照及自訂原因見第 2.3 節。本文在現有大學情境中使用「社團／社群」指 `foaf:Group` 實體；演算法產生的重疊社群是另一種分析結果，不直接等同於原始社團。

<a id="dataset-2-2"></a>

### 2.2. 現有功能與本版交接項目

> 原文來源：v0.5 原第 2.2 節。專案狀態依 [Sec1／Sec2 交付核對](../.scratch/multi-relationship-modeling/sec1-sec2-verification.md) 與現行 Schema 更新。

| 功能 | 目前狀態 |
| --- | --- |
| 資料產生器及隨機種子設定 | 已有合成命名、各欄位數量設定、隨機種子與生成版本紀錄 |
| RDF 資料生成、保存、載入 | 已有基礎功能 |
| 資料瀏覽及互動關係圖 | 已有基礎功能 |
| 三張形式脈絡表及三張關係脈絡表 | 已有基礎功能 |
| 資料驗證、版本及歷史紀錄 | 已有基礎功能 |
| RDF／RDFS Schema | 專案已有 [現行 Schema](../backend/app/ontology/schema.ttl)。本節另定獨立驗收用 Schema |
| 標準 RDFS 推理及推理結果比較 | 本節交付固定輸入與驗收條件，正式執行流程由推理模組負責 |
| 人物間關係與自訂規則 | 專案已有 R1、R2 推導及證據，R3、R4 各自生成 |
| 多重關係權重、頻率及距離分析 | 由下游分析模組使用，第 5–7 章保留資料需求與案例 |

三個 FCA 初始概念格分別由各自的形式脈絡建立。跨脈絡關係及其後續分析由 FCA／RCA 模組負責。

<a id="dataset-2-3"></a>

### 2.3. 現有 Ontology 與自訂關係規格（已確認）

> 原文來源：v0.5 原第 2.3 節（完整正文）。

資訊來源：研究者於 2026-11-26 補充的現行資料模型、[詞彙盤點](../.scratch/dataset-generator/vocabulary-inventory.md) 與 [現行 Schema](../backend/app/ontology/schema.ttl)。

**現有實體及身分詞彙**

| 實體／身分 | RDF 詞彙 | 來源 | 用途 |
| --- | --- | --- | --- |
| 人物 | `foaf:Person` | FOAF | 描述人物實體 |
| 社群（原始社團） | `foaf:Group` | FOAF | 描述社群或社團實體 |
| 課程 | `aiiso:Course` | AIISO | 描述課程實體 |
| 學生 | `ex:Student` | 專案自訂 | 標記學生身分 |
| 教師 | `ex:Teacher` | 專案自訂 | 標記教師身分 |

同一人物可兼具學生及教師身分。現行 Schema 已將兩個類別宣告為 `foaf:Person` 的子類別，修課與授課的 `rdfs:domain` 目前均為 `foaf:Person`。程式使用的 `ex:` 命名空間為 `https://example.org/national-science/`。驗收用 Schema 的角色公理見第 4.2 節。

**現有三種關係的對照**

| 關係 | RDF Property | RDF 儲存方向（主體 → 客體） | Relational Context 方向（列 → 欄） | 詞彙來源 |
| --- | --- | --- | --- | --- |
| 學生修習課程 | `ex:enrolledIn` | 學生 → 課程 | 人物 → 課程（修習） | 自訂 |
| 教師教授課程 | `ex:teachesCourse` | 教師 → 課程 | 人物 → 課程（教授） | 自訂 |
| 人物參與社群 | `foaf:member` | 社群 → 人物 | 人物 → 社群 | FOAF 重用 |

修課與授課的關係表維持現行人物 × 課程結構；實際列的身分篩選規格依現有系統為準。成員關係在產生表格時調整方向，不代表改寫 RDF 述詞或已宣告另一個逆向 Property。

**為什麼需要自訂 Relation？**

本專案採用 FOAF 與 AIISO 兩套既有 Ontology，描述人物、社群與課程等實體。然而，目前採用的既有詞彙中，缺少能直接表達「學生修習某門課」與「教師教授某門課」的關係屬性，因此透過自訂命名空間 `ex:` 擴充 `ex:enrolledIn` 與 `ex:teachesCourse`，補足人物與課程之間所需的語意。至於社群成員關係，FOAF 已提供 `foaf:member`，故直接重用，不另行自訂。

不同 Ontology 並非彼此隔離；RDF 可使用跨命名空間的詞彙建立關係。自訂選課與授課關係的原因是現行採用詞彙的語意不足，而非使用不同 Ontology 就無法建立關係。此說明不主張所有版本或其他相關本體均不存在相似詞彙。

目前採用的方式屬於本體重用與擴充（Ontology Reuse and Extension）。後續應延續此原則，先確認既有詞彙是否符合需求，再決定是否自訂人物間關係。

```mermaid
flowchart LR
    S[學生 ex:Student] -->|ex:enrolledIn 自訂| C[課程 aiiso:Course]
    T[教師 ex:Teacher] -->|ex:teachesCourse 自訂| C
    G[社群 foaf:Group] -->|foaf:member 重用| P[人物 foaf:Person]
```

圖中僅顯示三種 RDF 關係的儲存方向；學生、教師皆為人物身分，同一人物可以同時具有兩種身分。

<a id="dataset-2-4"></a>

### 2.4. 正式合成資料的命名與屬性設定

- 課程與社團可使用合理的虛構名稱。各資料集內，課程名稱彼此唯一，社團名稱彼此唯一。初始清單不足時依可重現的命名規則補足。
- 課程名稱至少符合一個已生成的領域，社團名稱至少符合一個已生成的主題。領域或主題為零時，使用同類唯一的中性名稱。保留研究者設定的數量和已生成的取值。
- 六類可變屬性各自設定最小與最大數量，允許明確設為 0–0。人物興趣預設 1–3，其餘五類預設 1–2。課程難度與社團類型各取一個值。候選容量、驗證範圍與 300 門課／100 個社團的規模回歸基準見 [開發規格](../.scratch/dataset-generator/spec.md)。
- 正式生成維持原有隨機分配及型別宣告。已保存的舊資料直接使用原始 RDF，保留其名稱、URI、屬性、關係與脈絡表語意。

<a id="dataset-3"></a>

## 3. 多重關係資料生成與推導

<a id="dataset-3-1"></a>

### 3.1. 初期關係類型與權重

> 原文來源：v0.5 原第 4.2 節（完整正文）。

初期先以四種人物間關係進行示範，不移除原本的人物、課程及社團脈絡。

| ID | 關係類型 | 關係定義／資料來源 | 示範權重 |
| --- | --- | --- | ---: |
| R1 | 共同修課 | 兩位人物修習同一門課，可由現有 RDF 推導 | 1 |
| R2 | 共同社團 | 兩位人物參與同一社團，可由現有 RDF 推導 | 2 |
| R3 | 好友 | 另行記錄或合成，不由共同修課直接推論 | 3 |
| R4 | 血緣 | 另行記錄或合成，不由其他關係直接推論 | 5 |

專案的固定人物間分析關係為 R1–R4，權重表的數值供研究示範。共同修課僅表示修習同一門課，血緣關係描述親屬語意。正式實驗的權重及敏感度分析由分析模組處理。 [固定分析層級與權重版本](../docs/adr/0003-fixed-relationship-analysis.md)

<a id="dataset-3-2"></a>

### 3.2. Ontology 詞彙、語意分類與關係階層

> 原文來源：v0.5 原第 4.3 節（完整正文；資料生成相關的詞彙與方向依據）。

第 2.3 節的 FOAF、AIISO 與專案自訂詞彙沿用現況。下表保留 v0.5 的候選名稱作為獨立驗收用 Schema 的詞彙對照。專案現行的 R1–R4 屬性分別是 `ex:sharedCourseWith`、`ex:sharedCommunityWith`、`rel:friendOf` 與 `ex:bloodRelatedTo`。 [現行 Schema](../backend/app/ontology/schema.ttl)

| 關係類型 | 候選 RDF Property | 語意分類 | 來源與方向 |
| --- | --- | --- | --- |
| 共同修課（R1） | `ex:coStudiesWith` | 學習關係 | 由共同修習同一課程推導；對稱 |
| 共同社團（R2） | `ex:sharesGroupWith` | 共同參與關係 | 由共同社團成員推導；對稱 |
| 好友（R3） | `ex:closeFriendOf` | 社交關係 | 另行記錄／生成；初期暫採對稱 |
| 血緣（R4） | `ex:bloodRelativeOf` | 親屬關係 | 另行記錄／生成；對稱 |
| 兄弟姊妹（延伸） | `ex:biologicalSiblingOf` | 血緣的子關係 | 另行記錄／生成；對稱 |
| 生物學親子（延伸） | `ex:biologicalParentOf` | 血緣的子關係 | 另行記錄／生成；有方向 |

延伸關係僅供 Ontology 階層討論，不新增至第 5、6 章原有四種關係實驗。使用「生物學親子／手足」是為避免把收養、繼親等關係不加區分地推論為血緣；是否需納入其他親屬關係待確認。

```mermaid
flowchart TD
    R[人物間關係] --> L[學習關係]
    R --> P[共同參與關係]
    R --> S[社交關係]
    R --> K[親屬關係]
    L --> R1[共同修課 R1]
    P --> R2[共同社團 R2]
    S --> R3[好友 R3]
    K --> R4[血緣 R4]
    R4 --> K1[生物學手足 延伸]
    R4 --> K2[生物學親子 延伸]
```

圖中階層為候選語意分類；若各節點以 RDF Property 表示，子關係指向較一般的關係可使用 `rdfs:subPropertyOf`。圖示的分類不是經驗證的完整本體，也不代表各關係具有互斥性。

<a id="dataset-3-3"></a>

### 3.3. RDF／RDFS 表示與關係推導

> 原文來源：v0.5 原第 4.4 節。

以下為 v0.5 候選關係階層的 Turtle 示意。獨立案例使用第 6.4 節的固定版本。

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:personRelation a rdf:Property ;
    rdfs:domain foaf:Person ;
    rdfs:range foaf:Person .

ex:learningRelation a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .
ex:sharedParticipationRelation a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .
ex:socialRelation a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .
ex:kinshipRelation a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .

ex:coStudiesWith a rdf:Property ;
    rdfs:subPropertyOf ex:learningRelation .
ex:sharesGroupWith a rdf:Property ;
    rdfs:subPropertyOf ex:sharedParticipationRelation .
ex:closeFriendOf a rdf:Property ;
    rdfs:subPropertyOf ex:socialRelation .
ex:bloodRelativeOf a rdf:Property ;
    rdfs:subPropertyOf ex:kinshipRelation .
ex:biologicalSiblingOf a rdf:Property ;
    rdfs:subPropertyOf ex:bloodRelativeOf .
ex:biologicalParentOf a rdf:Property ;
    rdfs:subPropertyOf ex:bloodRelativeOf .

ex:A a foaf:Person ;
    ex:coStudiesWith ex:B ;
    ex:biologicalSiblingOf ex:B .
ex:B a foaf:Person .
```

在 RDFS 推論下，由 `ex:A ex:biologicalSiblingOf ex:B` 可以推得 `ex:A ex:bloodRelativeOf ex:B`，並進一步推得較一般的親屬關係。RDFS 本身不會自動實現對稱、共同修課的跨邊推導、權重繼承或距離運算；這些規則需由應用程式、查詢或其他適當的語意規則明確實現。`rdfs:domain` 和 `rdfs:range` 用於型別推論，不等同於資料驗證限制。

| 推導項目 | 初期候選處理方式 |
| --- | --- |
| 共同修課 | 兩位不同人物透過 `ex:enrolledIn` 指向同一門課時，由查詢或後端建立關係 |
| 共同社團 | 同一 `foaf:Group` 透過 `foaf:member` 指向兩位不同人物時，由查詢或後端建立關係 |
| 好友、血緣 | 不從共同修課或共同社團自動推得，須有獨立來源或生成規則 |
| 語意上位關係 | 依 `rdfs:subPropertyOf` 推論，保留推導來源 |
| 關係方向 | 對稱關係可在分析時統一為無序人物配對；方向性關係保留原始方向，是否對稱化另行確認 |

<a id="dataset-3-4"></a>

### 3.4. 對資料產生器、RDF 與 RCA 的影響

> 原文來源：v0.5 原第 4.7 節（完整正文）。

- 保留現有三張形式脈絡及三張關係脈絡；視 RCA 方法新增人物 × 人物的關係脈絡。
- 共同修課、共同社團可分別由 `ex:enrolledIn` 和 `foaf:member` 推導，避免與原始資料不一致；`ex:teachesCourse` 保留原有授課語意，不將共同授課或師生關係自動視為共同修課。
- 好友與一般血緣沿用各自的合成規則或獨立來源，避免自我關係及重複關係。生物學手足與親子可用獨立資料驗證。 [既有 Ontology 語意建模規格](../.scratch/ontology-semantic-modeling/spec.md)
- 若需要保存每筆關係的頻率、來源等資訊，須設計可表示關係附加資訊的 RDF 模型，例如關係資源節點，具體詞彙待確認。一般 RDF 三元組不會直接帶有第四個權重或頻率欄位；可另外保存關係觀察資源並連結來源、目標、類型、期間及次數。
- 同一對人物共同修課多門或參與多個社團時，保留各項來源證據；初期二元距離每種關係僅計一次，不將共同課程數直接當成實際互動次數。
- 保存 Ontology／推導規則版本與分析用關係選取策略，避免 Schema 調整使舊實驗難以重現。
- RCA 初期仍可使用二元 Relational Context；是否納入上位關係、推導關係、權重或頻率，及如何處理關係縮放，需另外確認。不可直接假設標準二元 RCA 已支援加權關係。
- 資料驗證須檢查原始事實與推導關係的一致性、配對方向、重複計算及權重配置完整性。
- 新增生成規則時，保存完整設定、產生器版本與隨機種子；保留舊資料集，不應默默改變其語意。
- 目前先保留隨機生成策略；依興趣相似度生成關係屬於另一種資料生成假設，未經確認不納入本階段。

<a id="dataset-3-5"></a>

### 3.5. 標準 RDFS 推理與自訂關係推導（新增）

> 原文來源：v0.5 原第 4.10 節。

**跨模組需求 RDFS-02：** 由推理模組以固定版本的 RDF 資料集與 Schema 執行標準 RDFS，輸出閉包與新增三元組。候選後端為 RDFLib 搭配 OWL-RL 套件的 RDFS 語意模式（`RDFS_Semantics`）。引擎、套件版本與執行方式由推理模組確認。

| 需求 | 標準 RDFS | 自訂規則／應用程式 |
| --- | --- | --- |
| 子類別、子屬性及階層傳遞 | 支援 | 不必重複實作 |
| Domain／Range 型別推理 | 支援 | 資料驗證仍另外處理 |
| 共同修課、共同社團 | 不直接支援 | SPARQL CONSTRUCT 或 Python 規則 |
| 對稱、逆向關係 | 不直接支援 | 明確規則或分析配對正規化 |
| 權重繼承、頻率及距離 | 不支援 | 分析模型另外計算 |
| FCA／RCA 及重疊分群 | 不支援 | 由後續分析模組執行 |

**候選自訂規則 R1：共同修課。** 以下為 SPARQL 示意，與第 4.3 節既有候選詞彙一致。使用不同人物配對，排除自我關係；同一對人物共同修習多門課時，二元關係三元組僅出現一次，來源課程證據仍可另外保留。

```sparql
PREFIX ex: <https://example.org/national-science/>
CONSTRUCT { ?a ex:coStudiesWith ?b . }
WHERE {
  ?a ex:enrolledIn ?course .
  ?b ex:enrolledIn ?course .
  FILTER (?a != ?b)
}
```

R2 共同社團採相同原則，以 `?group foaf:member ?a, ?b` 為配對來源，使用 `ex:sharesGroupWith` 表達結果。查詢使用驗收用 Schema 的候選屬性。對稱配對可產生雙向三元組，分析時統一成無序配對並去重。好友、血緣須有獨立事實作為依據。

<a id="dataset-4"></a>

## 4. RDF 資料與 Context 擴充

<a id="dataset-4-1"></a>

### 4.1. 本體重用與擴充的後續規劃

> 原文來源：v0.5 原第 4.8 節。

現有三種跨實體關係與未來 R1–R4 人物間關係應分層處理。前者是原始大學情境的關係事實，後者是距離與重疊分群的候選分析關係。現階段不將兩者全部放入同一權重表，也不要求替既有選課、授課或成員三元組直接加權。

| 層次 | 現有基礎／後續處理 | 狀態 |
| --- | --- | --- |
| 既有詞彙 | 保留 FOAF、AIISO 與第 2.3 節既有自訂詞彙，不任意更名或修改外部本體 | 現行規格已確認 |
| 自訂詞彙 Schema | 沿用已盤點的完整 URI 與現行宣告，另以 v0.5 候選公理建立獨立驗收用 Schema | 測試公理已定，正式推理採用的公理由推理模組確認 |
| RDFS 推理 | 將原始 RDF 與指定版本 Schema 合併後求語意閉包；保存推理新增事實 | 新增規劃；待開發 |
| 關係推導 | 利用原始選課及成員事實建立共同修課、共同社團關係 | 候選方法 |
| 人物間關係 | 好友與一般血緣依獨立原始事實生成或匯入，沿用現行詞彙與生成規則 | 現有功能 |
| 權重與頻率 | 對選定的分析關係設定實驗權重；頻率另定義事件與期間 | 待確認 |
| RCA | 保留現有三張形式脈絡及三張關係脈絡；若每種 R1–R4 各建一張人物 × 人物表，候選架構為 3 張形式脈絡、7 張關係脈絡 | 待確認，非已完成 |

**候選公理與已宣告型別的 RDF 示意**

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:Student a rdfs:Class ;
    rdfs:subClassOf foaf:Person .
ex:Teacher a rdfs:Class ;
    rdfs:subClassOf foaf:Person .
ex:enrolledIn a rdf:Property ;
    rdfs:domain ex:Student ;
    rdfs:range aiiso:Course .
ex:teachesCourse a rdf:Property ;
    rdfs:domain ex:Teacher ;
    rdfs:range aiiso:Course .

# 合成示例：使用已確認的關係名稱與方向
ex:A a foaf:Person, ex:Student ;
    ex:enrolledIn ex:Course1 .
ex:B a foaf:Person, ex:Student ;
    ex:enrolledIn ex:Course1 .
ex:T a foaf:Person, ex:Teacher ;
    ex:teachesCourse ex:Course1 .
ex:Course1 a aiiso:Course .
ex:Group1 a foaf:Group ;
    foaf:member ex:A, ex:B .
```

上例使用專案命名空間及合成實體。`domain`／`range` 供型別推論，原始身分紀錄是否符合生成規格由資料驗證確認。`foaf:member` 沿用原有語意。

若依候選規則分析此例，A、B 具有共同修課及共同社團兩種分析關係；不代表兩人是好友或血緣，也不能據此認定互動次數。T 的授課事實仍保留於原有關係脈絡。推導可由後端或查詢實作，非單靠 RDFS 自動完成。

詞彙定義、原始 RDF 資料及權重實驗設定各自管理，便於保存獨立版本並用同一資料集做對照。正式檔案配置與外部 Schema 依賴由各模組決定。

<a id="dataset-4-2"></a>

### 4.2. 驗收用 RDFS Schema 與正式推理範圍

> 原文來源：v0.5 原第 4.9 節。

**跨模組需求 RDFS-01：** 正式推理使用獨立、可版本化的 Schema。推理模組負責選定正式公理與外部 Schema 依賴。本節固定下表的 v0.5 候選公理作為獨立驗收版本。

| 詞彙 | 驗收公理 | 預期推理能力 |
| --- | --- | --- |
| `ex:Student` | `rdfs:subClassOf foaf:Person` | 學生屬於人物 |
| `ex:Teacher` | `rdfs:subClassOf foaf:Person` | 教師屬於人物；不排除同時為學生 |
| `ex:enrolledIn` | `rdfs:domain ex:Student`；`rdfs:range aiiso:Course` | 由修課事實推論學生及課程型別 |
| `ex:teachesCourse` | `rdfs:domain ex:Teacher`；`rdfs:range aiiso:Course` | 由授課事實推論教師及課程型別 |
| `foaf:member` | 重用 FOAF 詞彙與原始方向 | 供 R2 自訂規則讀取社團 → 人物的成員事實 |
| R1–R4 及延伸關係 | 第 3.3 節的候選 `rdfs:subPropertyOf` 階層 | 由具體人物關係推論其上位關係 |

第 6.4 節提供獨立 RDF 與 Schema 的 Turtle 內容。該驗收版本以明列的 Schema 公理為準。正式推理載入的外部 Schema 及其版本應由推理模組記錄。

RDFS 的 `domain`／`range` 是推理公理而非輸入限制。若將一位原始資料僅標為教師的人放入修課關係，推理會增加學生型別，而不會自動報錯。是否符合資料產生規則，須由既有驗證程式另行檢查；學生與教師可兼具，不應直接把雙身分當成錯誤。原始型別缺失與明確違反生成規格應分開處理。

<a id="dataset-4-3"></a>

### 4.3. 版本交接、資料保存與來源追蹤

> 原文來源：v0.5 原第 4.11 節。

**資料重現。** 保存產生器版本、完整生成設定、隨機種子、命名資源版本及原始 RDF 快照。使用相同的生成版本與參數時，以實體、名稱、屬性、關係和 URI 的 RDF 圖等價性驗收。舊資料直接使用已保存的 RDF，缺少的歷史資訊標示未知。

**推理交接。** 每次交接記錄資料集 ID、原始 RDF 快照版本及當次使用的 Schema 版本。推理結果回指同一組識別。研究者可對同一份 RDF 快照選用不同 Schema 分別執行，原始 RDF 快照保持原樣。

以下流程為下游推理與分析的介接參考。第 6.4 節的缺型別案例採獨立驗收，原始檢查與推理各自執行。正式流程如何處理驗證錯誤由推理模組決定。

```mermaid
flowchart TD
    A[原始 RDF 資料集] --> V[原始資料驗證]
    S[固定版本 RDFS Schema] --> R[標準 RDFS 推理]
    V --> R
    R --> D[RDFS 新增三元組]
    R --> Q[自訂關係推導 可選]
    Q --> R2[必要時再次 RDFS 推理]
    R2 --> E[規則新增及後續 RDFS 事實]
    D --> F[分析資料來源選取]
    E --> F
    V --> F
    F --> C[Formal Context / Relational Context]
    F --> W[固定分析層級及權重去重]
    C --> L[FCA / RCA]
    W --> G[距離與重疊分群]
    L --> G
```

**跨模組需求 RDFS-03：** 推理結果保存於獨立 RDF 圖或等效版本化儲存區，原始 RDF 快照保持原樣。邏輯資料層如下：

| 資料層 | 內容 |
| --- | --- |
| 原始資料 A | 生成或匯入的實體、屬性、關係事實 |
| Schema S | 專案公理及本次載入的外部 Schema |
| 標準推理新增 I | `closure_RDFS(A ∪ S) − (A ∪ S)`；完整閉包另可查閱 |
| 規則新增 J | 自訂規則新產生、先前閉包尚未包含的三元組 |
| 後續推理新增 K | 對含 J 的圖再進行 RDFS 推理後新增的事實 |
| 分析輸入 | 依實驗設定選取原始與各推理層的領域事實；不直接將全部 Schema 元資料轉成脈絡 |

RDFS 閉包可能含 `rdf:Property`、`rdfs:Resource` 等通用型別及 Schema 推理結果；完整新增三元組數量與領域分析所用新增事實數量應分開報告。來源標記需至少辨識原始、RDFS、自訂規則及規則後 RDFS；同一事實可能有多個證據。若推理引擎未提供完整證明鏈，介面不得聲稱可逐條還原完整推理證明。MVP 可展示來源階段與手工案例的適用公理。

初期候選流程為標準閉包 → 一輪 R1/R2 規則 → 再做標準閉包。若日後引入會互相觸發的規則，須另定聯合迭代與終止條件，不假設目前一次執行即適用所有規則。RDFS 的閉包與 RCA 的迭代收斂是不同步驟。

每次推理工作至少保存資料集 ID／版本、Schema ID／版本及外部依賴、引擎及版本、推理模式、規則版本、分析詞彙白名單、開始及完成時間、狀態、三元組統計、結果位置。失敗或取消不可發布為完整結果。相同輸入、Schema、規則及引擎設定應重現等價 RDF 圖；不要求 Turtle 文字排序相同。

<a id="dataset-4-4"></a>

### 4.4. 推理資料與 Formal Context／Relational Context 整合（新增）

> 原文來源：v0.5 原第 7.4 節。

**跨模組需求 RDFS-05：** 脈絡表模組保留既有三張形式及三張關係脈絡，並依其規格提供三種分析來源：原始 RDF、原始＋標準 RDFS 推理、原始＋RDFS＋自訂規則及後續推理。每次分析結果保存來源模式及 Schema／規則版本。本節提供原始快照和第 6.4 節的驗收資料。

- 比較前固定人物、課程、社團的物件集合與屬性欄位（或明確另報推理發現新物件的實驗）；避免把物件集合改變誤認為推理新增屬性的效果。
- Formal Context 可從選定的領域類型取得二元屬性；通用 `foaf:Person` 若對全部人物皆為真，可能不提供區分能力，可作為控制案例，不必強制作為正式特徵。
- Relational Context 保持修課、授課、成員方向的現有規格；人物間 R1–R4 各自是否新增脈絡仍待確認。RDFS 上位關係可用於語意分析，但須以白名單或固定分析層級控制冗餘。
- 合成資料中 0 表示在選定輸入圖中未取得對應事實，不等於 RDF 開放世界語意下已證明為假；真實資料的未知值處理另議。
- FCA／RCA 可比較概念數、extent／intent、候選社群及品質變化；權重仍由距離模組另行處理，不能直接宣稱標準 RCA 支援加權。

原始產生器若早已完整宣告 `foaf:Person` 及學生、教師型別，RDFS 可能不增加這部分領域事實；此結果應如實記錄，不為增加推理數量而刪改既有資料。缺少型別的案例是獨立測試，不代表改變正式生成假設。

<a id="dataset-5"></a>

## 5. 關係權重與互動頻率資料設定

<a id="dataset-5-1"></a>

### 5.1. 權重設定方式

> 原文來源：v0.5 原第 4.5.1 節（完整正文）。

初期建議將權重存於可版本化的實驗設定，依 RDF Property URI 或穩定的關係類型 ID 對應數值；原始 RDF 不需要因不同權重實驗而重新生成。若需要以 RDF 保存預設權重或實驗設定，也可定義專案自訂的 `ex:defaultWeight` 等詞彙，但 RDFS 不會因此自動計算或繼承權重。

| 層次 | 保存內容 |
| --- | --- |
| Ontology／Schema | 關係定義、URI、階層與語意版本 |
| RDF 資料集 | 人物、關係事實、來源與必要觀察紀錄 |
| 實驗設定 | 關係選取規則、權重、頻率函數、去重策略及版本 |
| 實驗結果 | 距離、社群、評估結果與所使用的資料／設定版本 |

<a id="dataset-5-2"></a>

### 5.2. 關係資料與頻率定義

> 原文來源：v0.5 原第 4.6 節（完整正文）。

每筆人物間的關係，建議至少保存來源人物、目標人物、關係類型、資料來源（原始／推導／合成）及必要的互動紀錄。

權重建議保存於實驗設定，以便在同一資料集上比較不同權重，而不必重新生成原始資料。互動頻率則應有明確的計算單位與觀察期間，例如同一個月內的互動次數；目前期間與互動事件定義尚未確認。

需要確認的語意：

- 同一對人物共同修習多門課，應視為一種關係，還是將門數納入關係強度？
- 共同修課、共同社團的數量是否可作為互動頻率的代理變數？兩者不能未經確認即視為實際互動次數。
- 好友、血緣關係存在但觀察期間未發生互動時，距離如何計算？
- 初期是否採用對稱關係？若日後加入父母與子女等方向性關係，須保留原始方向語意。

<a id="dataset-6"></a>

## 6. 研究測試資料集

<a id="dataset-6-1"></a>

### 6.1. 小型資料集

> 原文來源：v0.5 原第 6.1 節（完整正文）。

使用五個匿名人物節點 A、B、C、D、E，建立兩個預期重疊的人物社群。此手工案例沿用既有 [RDF](../backend/tests/fixtures/aecommunity.ttl) 與 [資料設定](../backend/tests/fixtures/aecommunity.json)，與隨機生成資料集分開。示範距離採各成立關係權重加總後取倒數，省略互動頻率。

| 人物組合 | 存在的關係 | 總權重 | 距離 |
| --- | --- | ---: | ---: |
| A、B | 共同修課、共同社團 | 3 | 1/3 |
| A、C | 好友 | 3 | 1/3 |
| B、C | 共同社團 | 2 | 1/2 |
| C、D | 共同修課、共同社團 | 3 | 1/3 |
| C、E | 好友 | 3 | 1/3 |
| D、E | 血緣 | 5 | 1/5 |

其餘人物組合在本合成案例中沒有直接關係。既有 RDF 以 Course AB、Course CD 和三個獨立社團保存對應的來源事實。 [既有案例驗收](../.scratch/overlapping-community-detection/issues/01-reproduce-a-e-communities.md)

```mermaid
graph LR
    A((A)) ---|共同修課／社團| B((B))
    A ---|好友| C((C))
    B ---|共同社團| C
    C ---|共同修課／社團| D((D))
    C ---|好友| E((E))
    D ---|血緣| E
```

<a id="dataset-6-2"></a>

### 6.2. 距離矩陣（測試案例參考）

> 原文來源：v0.5 原第 6.2 節（完整正文）。

| 人物 | A | B | C | D | E |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 0 | 1/3 | 1/3 | ∞ | ∞ |
| B | 1/3 | 0 | 1/2 | ∞ | ∞ |
| C | 1/3 | 1/2 | 0 | 1/3 | 1/3 |
| D | ∞ | ∞ | 1/3 | 0 | 1/5 |
| E | ∞ | ∞ | 1/3 | 1/5 | 0 |

<a id="dataset-6-3"></a>

### 6.3. 初步分群方法與預期結果（測試案例參考）

> 原文來源：v0.5 原第 6.3 節（完整正文，僅作資料驗證參考）。

暫以距離門檻 `τ = 0.5` 示範，保留距離小於或等於門檻的連線。單純使用連通分量會因 C 連接兩邊而合併成一群，無法呈現預期重疊。因此示範採用「群內任意兩個人物均符合距離門檻」的條件，找出極大團（maximal clique，暫以至少三名成員為例）。

| 社群 | 預期成員 |
| --- | --- |
| 社群 1 | A、B、C |
| 社群 2 | C、D、E |
| 重疊成員 | C |

```mermaid
flowchart TB
    G1[社群 1] --- A((A))
    G1 --- B((B))
    G1 --- C((C))
    G2[社群 2] --- C
    G2 --- D((D))
    G2 --- E((E))
```

這組結果作為資料交接與下游分群的參考基準。同一資料交給分群模組時，可用兩個社群與唯一重疊成員 C 核對結果。正式研究的群組選擇與 RCA 策略由分析模組定義。

<a id="dataset-6-4"></a>

### 6.4. 獨立 RDFS 驗收資料與預期結果

> 原文來源：v0.5 原第 4.12 節。

同一份手工 RDF 供原始資料檢查與 RDFS 推理各自驗收。原始資料只宣告 B 為學生及 Group1 為社團。刻意省略 A 的學生型別、T 的教師型別、A／B／T 的人物型別，以及 Course1 的課程型別。正式合成資料仍沿用既有型別宣告。

**原始 RDF（A）**

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix test: <https://example.org/national-science/test/rdfs-v05/> .

test:A ex:enrolledIn test:Course1 .
test:B a ex:Student ; ex:enrolledIn test:Course1 .
test:T ex:teachesCourse test:Course1 .
test:Group1 a foaf:Group ; foaf:member test:A, test:B .
test:A ex:biologicalSiblingOf test:B .
```

**驗收用 Schema（S）**

將下列公理作為固定的 v0.5 驗收用 Schema。R1、R2 及血緣上位關係使用第 3.2 節所列的候選屬性。

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:Student a rdfs:Class ; rdfs:subClassOf foaf:Person .
ex:Teacher a rdfs:Class ; rdfs:subClassOf foaf:Person .
ex:enrolledIn a rdf:Property ; rdfs:domain ex:Student ; rdfs:range aiiso:Course .
ex:teachesCourse a rdf:Property ; rdfs:domain ex:Teacher ; rdfs:range aiiso:Course .

ex:personRelation a rdf:Property ; rdfs:domain foaf:Person ; rdfs:range foaf:Person .
ex:learningRelation rdfs:subPropertyOf ex:personRelation .
ex:sharedParticipationRelation rdfs:subPropertyOf ex:personRelation .
ex:socialRelation rdfs:subPropertyOf ex:personRelation .
ex:kinshipRelation rdfs:subPropertyOf ex:personRelation .
ex:coStudiesWith rdfs:subPropertyOf ex:learningRelation .
ex:sharesGroupWith rdfs:subPropertyOf ex:sharedParticipationRelation .
ex:closeFriendOf rdfs:subPropertyOf ex:socialRelation .
ex:bloodRelativeOf rdfs:subPropertyOf ex:kinshipRelation .
ex:biologicalSiblingOf rdfs:subPropertyOf ex:bloodRelativeOf .
ex:biologicalParentOf rdfs:subPropertyOf ex:bloodRelativeOf .
```

**分階段預期結果**

| 驗收 ID | 測試內容 | 預期結果 |
| --- | --- | --- |
| RDFS-T01 | B 為 Student；子類別推理 | B 為 `foaf:Person` |
| RDFS-T02 | A 修課、T 授課；Domain／Range | A 為 Student、T 為 Teacher，兩者皆為 Person，Course1 為 Course |
| RDFS-T03 | A 對 B 為生物學手足 | 推得 `bloodRelativeOf`、`kinshipRelation`、`personRelation` |
| RDFS-T04 | 只執行標準 RDFS | 不會因共同修課或同社團自動生成 R1、R2；不自動補好友或逆向關係 |
| RDFS-T05 | 開啟 R1／R2 自訂規則 | A、B 形成共同修課與共同社團關係，證據分別為 Course1 與 Group1。授課者 T 及自我配對不出現在兩種關係中 |
| RDFS-T06 | 再做標準推理 | 由新增的 R1、R2 推得 `learningRelation`、`sharedParticipationRelation` 及上位 `personRelation`。A 指向 B 的 `personRelation` 已由手足推得時，仍只在最初新增的階段計一次 |
| RDFS-T07 | 檢查原始／推理資料 | 原始 RDF 未改寫；已有三元組不計為新增；重跑圖等價 |
| RDFS-T08 | 距離模組參考 | A、B 有 R1、R2、R4，示範權重合計 1+2+5=8，無頻率加權距離為 1/8，每個分析類型各計一次 |
| RDFS-T09 | 脈絡表模組參考 | 相同物件與欄位集合下可追蹤型別及關係的 0/1 差異，原始 RDF 關係方向保持一致 |
| RDFS-T10 | 獨立原始資料檢查 | 檢查原始 RDF 時回報 A 的修課關係缺少學生型別。另行執行標準 RDFS 時應推得 A 為學生，並分別保存兩次檢查的結果 |

驗收逐項核對上述必要與禁止事實。完整新增三元組數另行記錄。獨立案例如在其他 Schema 下執行，應明示使用的版本及對應的預期結果。

**跨模組需求 RDFS-04：** 正式推理工作與結果瀏覽由推理模組負責。v0.5 的介面參考包含資料集、Schema 和模式選擇、背景工作與取消、三元組統計及按實體、屬性、來源查詢。實際 API 與介面由該模組設計。

<a id="dataset-7"></a>

## 7. 資料驗證與實驗重現

<a id="dataset-7-1"></a>

### 7.1. 比較設計與控制變因

> 原文來源：v0.5 原第 9.1 節（資料集及控制變因相關段落）。

固定原始資料集及其他實驗條件，逐步增加研究因素，避免把資料生成方式改變所造成的差異誤認為演算法改善。

各組先固定 Ontology 版本、推導規則及分析層級，避免語意定義變動造成混淆。若欲評估 Ontology 層級策略的貢獻，可另設對照實驗，而非同時調整權重及語意規則。

<a id="dataset-7-2"></a>

### 7.2. 評估方向（待確認）

> 原文來源：v0.5 原第 9.2 節（相關表列及備註）。

| 評估項目 | 候選驗證方式 |
| --- | --- |
| 資料正確性 | RDF、脈絡表及推導關係一致性；檢查 `ex:enrolledIn`、`ex:teachesCourse` 的人物 → 課程方向，以及 `foaf:member` 的社群 → 人物方向與關係表轉置結果 |
| 語意正確性 | 手工驗證共同修課、共同社團及上位關係推導；確認好友、血緣不被錯誤推導 |
| 權重與語意整合 | 對照固定層級與上下位重複計入案例；比較權重與分析層級變化對距離、分群的影響 |
| 分群正確性 | 使用具有預期重疊社群的合成資料驗證 |
| 效能與穩定性 | 比較不同資料規模、隨機種子、權重及門檻下的結果與執行時間 |

手工案例只能驗證方法是否符合預期，不能單獨證明演算法優越性。後續需要多組資料集及適當比較基準；是否匯入真實資料及如何取得社群標註，仍待確認。

<a id="dataset-7-3"></a>

### 7.3. RDFS 推理的獨立對照實驗（新增，待確認）

> 原文來源：v0.5 原第 9.3 節。

保留第 9.1 節 E1–E5 權重與 RCA 比較，另設語意推理實驗，避免把 RDFS、自訂規則、權重和 RCA 同時改變造成混淆。

| 實驗 | 分析輸入 | 主要比較目的 |
| --- | --- | --- |
| S0 | 原始 RDF | 推理前基準 |
| S1 | 原始 RDF＋標準 RDFS 領域推理事實 | S1 對 S0：標準推理的增量影響 |
| S2 | S1＋共同修課、共同社團等自訂規則及必要的再推理 | S2 對 S1：自訂推導與其後續語意推理的整體影響 |

固定資料集、隨機種子、Schema 版本、物件集合、分析欄位、權重、分群方法、距離門檻與其他參數；記錄不同模式下無法取得的關係，不補造缺失值。若某實驗無有效人物間關係，應標記不可比較或依預先規定處理，不強行產出分群分數。若需獨立估計規則後再推理的貢獻，可拆 S2 為規則新增與再推理兩組。

評估：原始與新增領域三元組數、手工驗收通過率、Context 變更格數、概念格結構、分群成員及品質（有可靠標註時才使用 ONMI 等外部指標）、運算時間與資料規模。推理新增三元組較多不表示結果較佳；無變化也屬有效研究結果。

<a id="dataset-8"></a>

## 8. Section 1 交付與跨模組驗收

> 原文來源：v0.5 原第 8 章。下表依本輪決議調整交付歸屬。

| 負責範圍 | 功能 | 最小交付及驗收條件 |
| --- | --- | --- |
| Section 1 | 正式合成資料與重現 | 名稱同類唯一、符合屬性或採中性名稱。保存完整生成設定、種子與資源版本，重生成的圖語意一致。舊快照可載入 |
| Section 1 | 原始資料與版本交接（RDFS-03 資料端） | 保留原始 RDF。交接可取得資料集 ID、快照版本及當次 Schema 版本，同一 RDF 可搭配不同版本 |
| Section 1 | 獨立驗收資料 | 五人案例可取用。RDFS 案例可取用原始 RDF、驗收 Schema 與 T01–T10 的分階段對照。原始資料檢查與推理分別驗收 |
| Ontology／推理 | 正式公理、標準 RDFS 與自訂規則（RDFS-01、02） | 以固定的驗收用 Schema 核對 T01–T06，正式公理另行選定 |
| 推理 | 結果、來源及工作瀏覽（RDFS-03 結果端、04） | 保存結果和實際輸入版本，核對 T07 與 T10 的結果區別 |
| 脈絡表／分析 | 來源切換、距離與分群（RDFS-05、T08–T09） | 使用固定資料與欄位核對來源差異。保留五人案例的距離及重疊成員作為參考 |
| 實驗 | 權重、頻率及結果重現 | 依實驗設定保存資料、Schema、規則、推理來源、權重、頻率、門檻、演算法與結果版本 |

<a id="dataset-9"></a>

## 9. 下次會議交付清單與行動項目

<a id="dataset-9-1"></a>

### 9.1. 本文件已準備的討論材料

> 原文來源：v0.5 原第 10.1 節（相關項目）。

- 教授建議與本輪決議對照、正式合成資料的命名規則，以及現有實體、關係與脈絡表說明。
- 原始 RDF、快照與 Schema 的版本交接條件。
- 既有五人重疊社群案例，以及獨立 RDFS 案例的 Turtle 輸入、驗收 Schema 和逐階段預期。
- 下游推理結果瀏覽、Context 來源切換與 S0–S2 對照實驗參考。

<a id="dataset-9-2"></a>

### 9.2. 待完成或確認事項

> 原文來源：v0.5 原第 10.2 節（相關表列及原始時程）。

| 任務 | 建議負責人 | 期限／狀態 |
| --- | --- | --- |
| 選定正式 RDFS Schema 公理、外部依賴、引擎版本及原始資料驗證失敗時的處理 | 推理模組、研究者、教授 | 待確認 |
| 在正式推理模組接上獨立 RDFS 驗收資料與來源紀錄 | 推理模組 | 依推理模組規劃 |
| 確認分析來源切換與人物間關係脈絡的使用方式 | 脈絡表模組 | 待確認 |
| 確認正式實驗的權重與頻率設定 | 研究者、教授 | 待研究設計確認 |
| 研究實驗與品質評估 | 研究者；方法與教授討論 | 原規劃 12 月 |

原始時程：教授於 00:13:59–00:14:43 提出 11 月底將研究推進至一定階段，12 月執行實驗與撰寫報告，12 月底前完成研究部分。此為 11 月 2 日會議的原始規劃，是否調整及目前實際進度待確認。表列負責人為建議分工，非逐字稿已明確指派者一律視為待確認。

<a id="dataset-9-3"></a>

### 9.3. 下次與教授討論的核心問題

> 原文來源：v0.5 原第 11 章（與資料集及資料生成有關的問題，保留原文編號）。

2. **Ontology 與關係模型。** 正式推理是否需引入其他本體詞彙？既有 FOAF、AIISO、自訂選課／授課與 R1–R4 是現行基礎。
3. **權重與語意：**權重是否由研究者依關係語意設定？是否需要文獻或其他依據？上下位關係應固定分析層級、選取最具體關係，或採其他方式聚合？
6. **實驗與資料：**目前合成資料是否足以支持研究？是否需要真實資料集、既有比較演算法與重疊社群品質指標？
7. **RDFS 推理。** 第 6.4 節使用 v0.5 候選公理驗收。正式推理是否採用同一組身分公理，以及是否獨立量測其研究貢獻，仍交由推理模組與研究設計確認。
8. **推理結果使用：**是否同意分開比較原始 RDF、標準 RDFS、RDFS 加自訂規則，並依固定分析層級防止推理關係重複加權？

---

## Section 1 交付核對清單

- [ ] 確認合成命名、六類可變屬性、既有三類實體、三種原始關係、六張脈絡表與舊資料相容。
- [ ] 確認原始 RDF 可重現、有快照版本，並以資料集 ID、快照版本及當次 Schema 版本完成可追溯交接。
- [ ] 確認兩份獨立驗收資料可取用。原始檢查與推理各自有預期結果，推理輸出按階段核對必須與不得出現的事實。
