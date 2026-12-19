# Ontology 語意建模：獨立開發規格（v0.5）

> 2026-12-11 規格整理。Section 2 負責正式 Ontology 詞彙、Schema、自訂推理規則及工作紀錄。

本節由上一節的原始 RDF 快照出發，定義正式 Schema，執行標準 RDFS 及選用的自訂規則，並保存各階段新增的事實和來源。 前一節見[Section 1 的原始資料交付](./Section1_資料集與資料產生器_原文擷取_v0.5.md#dataset-8)。

> 來源：《多重關係之重疊社群發現：研究進度與後續方法規劃》v0.5（2026-12-02）。
>
> 本節依 2026-12-04 訪談整理 Ontology 詞彙、正式公理及推理驗收，並保留歷史 Turtle 供比對。距離與分群的文件入口見 [演算法原始交付文件](./重疊社群發現演算法_獨立開發交付文件_v0.5.md)。
>
> 正式推理及固定脈絡對照已完成第一輪驗收。開發與決策依據見 [專案規格](../.scratch/ontology-semantic-modeling/spec.md)及[訪談紀錄](../.scratch/ontology-semantic-modeling/discussion.md)。 [第一輪驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)

## 本次更新摘要（編輯整理）

| 變更 | 本文件位置 |
| --- | --- |
| 更新現行功能狀態與 Ontology 定位 | 第 1、2、9 章 |
| 新增 RDFS-01～04 與 RDFS-T01～T10 | 第 10 章 |
| 新增 RDFS-05、三種 Context 來源模式 | 第 11 章 |
| 新增 S0–S2 對照實驗與更新研究流程 | 第 12 章 |
| 更新交付、驗收、待確認事項及原版變更紀錄 | 第 13、14 章 |
| 補充現行資料 Schema 與正式推理 Schema 的分工 | 第 10.1 節 |
| 補充階段比較與正式權重實驗的保存範圍 | 第 11、13.4 節 |
| 納入 2026-12-04 訪談決議，明定正式詞彙、推理順序、比較與驗收範圍 | 第 4、10–13 章 |

## 目錄

- [1. 現有資料結構與 Ontology 詞彙](#sec-1)
    - [1.1 現有資料結構](#sec-1-1)
    - [1.2 現有 Ontology 與自訂關係規格（已確認）](#sec-1-2)
    - [1.3 功能現況（相關項目）](#sec-1-3)
- [2. 研究需求與 Ontology 的定位](#sec-2)
- [3. 初期關係類型與權重](#sec-3)
- [4. Ontology 詞彙、語意分類與關係階層](#sec-4)
- [5. RDF／RDFS 表示與關係推導](#sec-5)
- [6. 語意階層與權重計算的整合](#sec-6)
    - [6.1 權重設定方式](#sec-6-1)
    - [6.2 上位關係是否重複加權？](#sec-6-2)
- [7. 關係資料與頻率定義](#sec-7)
- [8. 對資料產生器、RDF 與 RCA 的影響](#sec-8)
- [9. 本體重用與擴充的後續規劃](#sec-9)
- [10. RDFS Schema 與推理功能規格](#sec-10)
    - [10.1 RDFS Schema 定義與推理範圍（v0.5 新增）](#sec-10-1)
    - [10.2 標準 RDFS 推理與自訂關係推導](#sec-10-2)
    - [10.3 推理工作流程、資料保存與來源追蹤](#sec-10-3)
    - [10.4 推理結果介面與驗收案例（MVP）](#sec-10-4)
- [11. 推理資料與 Formal Context／Relational Context 整合](#sec-11)
- [12. RDFS 推理對照實驗與研究流程](#sec-12)
    - [12.1 候選研究流程](#sec-12-1)
    - [12.2 RDFS 推理的獨立對照實驗](#sec-12-2)
- [13. 下次會議交付、驗收與待確認事項](#sec-13)
    - [13.1 最小交付及驗收條件（原第 8 章）](#sec-13-1)
    - [13.2 評估方向（原第 9.2 節）](#sec-13-2)
    - [13.3 本文件已準備的討論材料（原第 10.1 節）](#sec-13-3)
    - [13.4 待完成或確認事項（原第 10.2 節）](#sec-13-4)
    - [13.5 下次與教授討論的核心問題（原第 11 章）](#sec-13-5)
- [14. v0.5 相較 v0.4 的變更紀錄](#sec-14)

---

<a id="sec-1"></a>

## 1. 現有資料結構與 Ontology 詞彙

<a id="sec-1-1"></a>

### 1.1 現有資料結構

原始實體、屬性、關係及六張脈絡表的來源結構見 [Section 1 §2.1](./Section1_資料集與資料產生器_原文擷取_v0.5.md#dataset-2-1)。本節處理對應詞彙的語意及推理規則。

<a id="sec-1-2"></a>

### 1.2 現有 Ontology 與自訂關係規格（已確認）

資訊來源：研究者於 2026-11-26 補充的現行資料模型。以下詞彙已對照現行資料 Schema 與正式推理 Schema。

**現有實體及身分詞彙**

| 實體／身分 | RDF 詞彙 | 來源 | 用途 |
| --- | --- | --- | --- |
| 人物 | `foaf:Person` | FOAF | 描述人物實體 |
| 社群（原始社團） | `foaf:Group` | FOAF | 描述社群或社團實體 |
| 課程 | `aiiso:Course` | AIISO | 描述課程實體 |
| 學生 | `ex:Student` | 專案自訂 | 標記學生身分 |
| 教師 | `ex:Teacher` | 專案自訂 | 標記教師身分 |

學生與教師可為同一人物的兩種身分。現行 Schema 已宣告兩者為 `foaf:Person` 的子類別，`ex:` 的完整命名空間為 `https://example.org/national-science/`。第一輪正式推理 Schema 已依第 10.1 節加入修課與授課身分推理。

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

<a id="sec-1-3"></a>

### 1.3 功能現況（相關項目）

第一輪已以固定版本的 Schema、標準 RDFS 與一輪自訂規則驗收。原有即時查看及歷史重算入口仍可使用。兩組資料及 8 次工作的環境和結果見 [第一輪推理驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)。

<a id="sec-2"></a>

## 2. 研究需求與 Ontology 的定位

教授於 00:03:19–00:05:39 提出不同關係應有不同權重，並以同學、同事、好友及血緣等關係為例；於 00:07:11–00:08:03 進一步討論同戶家人、父母子女、兄弟姊妹及關係重疊。這些內容支持研究需要先釐清關係的語意，再進行數值量化。

**逐字稿沒有明確提到 Ontology、指定本體詞彙或要求建立 RDFS Schema。** 以下是根據會議需求及研究者最新提出的 RDFS 定義與推理方向整理的候選規劃，而非教授已核定的研究方法。

| 層次 | 研究問題 | 預期產出 |
| --- | --- | --- |
| Ontology | 關係代表什麼？與其他關係有何語意關聯？ | 關係詞彙、定義、階層與推導規則 |
| RDF／RDFS | 如何表示實體與關係？如何依 Schema 取得隱含型別與上位關係？ | RDF 資料、Schema、標準推理結果及來源 |
| Weight | 不同關係在本研究中具有多少重要程度？ | 可調整且有版本的權重設定 |
| Frequency | 在固定觀察期間內實際互動多少次？ | 互動紀錄及頻率轉換規則 |
| Distance | 如何整合不同關係的強度？ | 人物間直接關係距離 |
| RCA／分群 | 如何運用關係概念及距離發現重疊社群？ | 候選社群、分群結果與解釋 |

Ontology 提供語意基礎，但不會自動決定關係權重，也不能保證親屬比朋友更親密。權重是研究者提出的模型假設，需說明依據並由實驗驗證。

```mermaid
flowchart TD
    A[Ontology 關係語意與階層] --> B[RDF 關係資料與推導]
    B --> C[分析用關係選取及去重]
    W[研究者設定關係權重] --> D[關係強度與距離]
    F[互動頻率] --> D
    C --> D
    C --> E[RCA 關係脈絡及概念]
    D --> G[重疊社群發現]
    E --> G
```

此圖表示候選資訊流，不是已確定的 RCA 演算法執行順序。

<a id="sec-3"></a>

## 3. 初期關係類型與權重

固定分析層級 R1–R4 及正式實驗權重由 [Section 3 §3](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-3) 定義。RDF 屬性、公理及上位語意見 [第 4 節](#sec-4)。

<a id="sec-4"></a>

## 4. Ontology 詞彙、語意分類與關係階層

第一輪沿用現行 R1–R4 詞彙，並重用 `ex:enrolledIn`、`ex:teachesCourse` 和 `foaf:member`。專案的 `ex:` 命名空間為 `https://example.org/national-science/`，`rel:` 為 `http://purl.org/vocab/relationship/`。

| 關係類型 | RDF Property | 直接上位關係 | 來源與方向 |
| --- | --- | --- | --- |
| 共同修課（R1） | `ex:sharedCourseWith` | 共同參與 `ex:sharedParticipationWith` | 由共同修習同一課程推導，對稱 |
| 共同社團（R2） | `ex:sharedCommunityWith` | 共同參與 `ex:sharedParticipationWith` | 由共同社團成員推導，對稱 |
| 好友（R3） | `rel:friendOf` | 社會關係 `ex:socialRelationshipWith`、相識 `foaf:knows` | 另行記錄或生成，對稱 |
| 血緣（R4） | `ex:bloodRelatedTo` | 生物學親屬 `ex:biologicalKinshipWith` | 由獨立血緣事實或生物學親屬細分類支持，對稱 |
| 親兄弟姊妹 | `ex:biologicalSiblingOf` | 血緣 `ex:bloodRelatedTo` | 另行記錄，對稱 |
| 生物學親子 | `ex:biologicalParentOf` | 血緣 `ex:bloodRelatedTo` | 另行記錄，父母指向子女 |

生物學親子與手足納入第一輪關係階層與驗收案例，分析時歸入 R4。此處的生物學親屬定義以血緣為依據。其他親屬關係的語意留待後續研究。

```mermaid
flowchart TD
    R[人物間關係] --> P[共同參與關係]
    R --> S[社會關係]
    R --> K[生物學親屬關係]
    P --> R1[共同修課 R1]
    P --> R2[共同社團 R2]
    S --> R3[好友 R3]
    K --> R4[血緣 R4]
    R4 --> K1[親兄弟姊妹 延伸]
    R4 --> K2[生物學親子 延伸]
```

RDFS 公理由子關係指向圖中的上位關係，使用 `rdfs:subPropertyOf`。共同參與、社會關係及生物學親屬的共同上位為 `ex:personRelation`，其兩端皆可推得 `foaf:Person`。查詢共同修課直接使用 R1。好友另有 `foaf:knows` 作為上位關係。

<a id="sec-5"></a>

## 5. RDF／RDFS 表示與關係推導

以下 Turtle 與實例的詞彙及命名空間已對齊第 4、10.1 節，使用 `https://example.org/national-science/`。第一輪開發與驗收採同一組 URI 和已確認公理。

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix rel: <http://purl.org/vocab/relationship/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:personRelation a rdf:Property ;
    rdfs:domain foaf:Person ;
    rdfs:range foaf:Person .

ex:sharedParticipationWith a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .
ex:socialRelationshipWith a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .
ex:biologicalKinshipWith a rdf:Property ;
    rdfs:subPropertyOf ex:personRelation .

ex:sharedCourseWith a rdf:Property ;
    rdfs:subPropertyOf ex:sharedParticipationWith .
ex:sharedCommunityWith a rdf:Property ;
    rdfs:subPropertyOf ex:sharedParticipationWith .
rel:friendOf a rdf:Property ;
    rdfs:subPropertyOf ex:socialRelationshipWith .
ex:bloodRelatedTo a rdf:Property ;
    rdfs:subPropertyOf ex:biologicalKinshipWith .
ex:biologicalSiblingOf a rdf:Property ;
    rdfs:subPropertyOf ex:bloodRelatedTo .
ex:biologicalParentOf a rdf:Property ;
    rdfs:subPropertyOf ex:bloodRelatedTo .

ex:A a foaf:Person ;
    ex:sharedCourseWith ex:B ;
    ex:biologicalSiblingOf ex:B .
ex:B a foaf:Person .
```

在 RDFS 推論下，由 `ex:A ex:biologicalSiblingOf ex:B` 可以推得 `ex:A ex:bloodRelatedTo ex:B`，並進一步推得較一般的親屬關係。RDFS 本身不會自動實現對稱、共同修課的跨邊推導、權重繼承或距離運算；這些規則需由應用程式、查詢或其他適當的語意規則明確實現。`rdfs:domain` 和 `rdfs:range` 用於型別推論，不等同於資料驗證限制。

| 推導項目 | 初期候選處理方式 |
| --- | --- |
| 共同修課 | 兩位不同人物透過 `ex:enrolledIn` 指向同一門課時，由查詢或後端建立關係 |
| 共同社團 | 同一 `foaf:Group` 透過 `foaf:member` 指向兩位不同人物時，由查詢或後端建立關係 |
| 好友、血緣 | 不從共同修課或共同社團自動推得，須有獨立來源或生成規則 |
| 語意上位關係 | 依 `rdfs:subPropertyOf` 推論，保留推導來源 |
| 關係方向 | 對稱關係可在分析時統一為無序人物配對；方向性關係保留原始方向，是否對稱化另行確認 |

<a id="sec-6"></a>

## 6. 語意階層與權重計算的整合

<a id="sec-6-1"></a>

### 6.1 權重設定方式

權重版本與階段比較見 [Section 3 §6](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-6)。

<a id="sec-6-2"></a>

### 6.2 上位關係是否重複加權？

上位關係作為語意查詢及來源解釋，計權規則見 [Section 3 §7](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-7)。

<a id="sec-7"></a>

## 7. 關係資料與頻率定義

互動事件、觀察涵蓋與距離由 [Section 4 §3.1](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-1) 定義。共同修課及共同社團提供關係證據。R1／R2 可用的證據與規則見 [第 10.2 節](#sec-10-2)。

<a id="sec-8"></a>

## 8. 對資料產生器、RDF 與 RCA 的影響

產生器提供原始快照、驗收資料與版本交接，見 [Section 1 §4.3](./Section1_資料集與資料產生器_原文擷取_v0.5.md#dataset-4-3)。固定脈絡來源切換見 [第 11 節](#sec-11)，配對涵蓋及下游交接見 [Section 4 §3.8](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-8)。

<a id="sec-9"></a>

## 9. 本體重用與擴充的後續規劃

選課、授課和社團成員是大學情境原有的跨實體關係。R1–R4 是供分析使用的人物間關係，固定分析層級與權重設定見第 6 章。

正式詞彙及階層見 [第 4 節](#sec-4)，推理與版本見 [第 10 節](#sec-10)。下方保留原候選設計供追溯。

**原文最小 RDF／RDFS Schema 示意（歷史參考）**

```turtle
@prefix ex: <https://example.org/university/> .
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

上例 `ex:` URI 與實體為示意；實際命名空間須以專案為準。`domain`／`range` 可供型別推論，不能取代現有資料驗證，也不能用來證明學生／教師身分原始紀錄正確。`foaf:member` 直接重用，不重新定義其外部語意。

這個原文示例中，依第 10.2 節的自訂規則，A、B 具有共同修課及共同社團兩種分析關係。T 的授課事實保留於授課脈絡。好友、血緣和互動次數分別需要各自的事實依據。

詞彙定義、原始 RDF 與權重實驗設定分別版本化，供同一資料集的控制變因實驗使用。第一輪載入的外部公理依第 10.1 節保存來源與版本。

<a id="sec-10"></a>

## 10. RDFS Schema 與推理功能規格

<a id="sec-10-1"></a>

### 10.1 RDFS Schema 定義與推理範圍（v0.5 新增）

**需求 RDFS-01** — 以現行 FOAF、AIISO、RELATIONSHIP 與自訂詞彙建立獨立版本的專案 RDFS Schema。以下為研究者確認的第一輪公理。

| 詞彙 | 公理 | 預期推理能力 |
| --- | --- | --- |
| `ex:Student` | `rdfs:subClassOf foaf:Person` | 學生屬於人物 |
| `ex:Teacher` | `rdfs:subClassOf foaf:Person` | 教師屬於人物；不排除同時為學生 |
| `ex:enrolledIn` | `rdfs:domain ex:Student`；`rdfs:range aiiso:Course` | 由修課事實推論學生及課程型別 |
| `ex:teachesCourse` | `rdfs:domain ex:Teacher`；`rdfs:range aiiso:Course` | 由授課事實推論教師及課程型別 |
| `foaf:member` | 重用現行詞彙及所需的外部公理 | RDF 為社團 → 成員 |
| `ex:personRelation` | `rdfs:domain foaf:Person`、`rdfs:range foaf:Person` | 由人物間關係推得兩端都是人物 |
| R1–R4 及親兄弟姊妹、生物學親子 | 第 4 章的 `rdfs:subPropertyOf` 階層 | 由具體人物關係推得上位關係 |

交付包含版控的 Turtle Schema、詞彙對照、公理清單、外部依賴紀錄與推理測試資料。第一輪只載入研究需要的外部公理，逐項記錄來源及版本，包含 `rel:friendOf rdfs:subPropertyOf foaf:knows`。第 5、9 章的 Turtle 使用示意命名空間，詞彙與公理以第 4、10.1 節為準。

正式推理 Schema 為 [`standard-rdfs-v1.ttl`](../backend/app/ontology/standard-rdfs-v1.ttl)，版本由 [`standard-rdfs-v1.json`](../backend/app/ontology/standard-rdfs-v1.json) 的 `university-rdfs/1` 識別。專案另保留 [`schema.ttl`](../backend/app/ontology/schema.ttl) 作為現行資料與即時查看的 Schema；其 `ex:enrolledIn`、`ex:teachesCourse` 的 domain 為 `foaf:Person`，不推得學生或教師身分。推理工作固定載入正式推理 Schema；`/api/schema` 回傳 `schema.ttl`，`/api/inference-schemas` 列出 `standard-rdfs-v*`。兩份 Schema 不混用，避免 `rdfs:domain` 公理衝突。

RDFS 的 `domain`／`range` 是推理公理而非輸入限制。若將一位原始資料僅標為教師的人放入修課關係，推理會增加學生型別，而不會自動報錯。是否符合資料產生規則，須由既有驗證程式另行檢查；學生與教師可兼具，不應直接把雙身分當成錯誤。原始型別缺失與明確違反生成規格應分開處理。

<a id="sec-10-2"></a>

### 10.2 標準 RDFS 推理與自訂關係推導

**需求 RDFS-02：** 提供可重現的標準 RDFS 推理工作，輸入固定版本的 RDF 資料集及 Schema，輸出閉包與新增三元組。第一輪以 RDFLib 7.6.0 與 OWL-RL 7.6.2 的 `RDFS_Semantics` 執行標準閉包，另以自訂規則處理共同關係。 [實際引擎、設定與驗收](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)

| 需求 | 標準 RDFS | 自訂規則／應用程式 |
| --- | --- | --- |
| 子類別、子屬性及階層傳遞 | 支援 | 不必重複實作 |
| Domain／Range 型別推理 | 支援 | 資料驗證仍另外處理 |
| 共同修課、共同社團 | 不直接支援 | SPARQL CONSTRUCT 或 Python 規則 |
| 對稱、逆向關係 | 不直接支援 | 明確規則或分析配對正規化 |
| 權重繼承、頻率及距離 | 不支援 | 分析模型另外計算 |
| FCA／RCA 及重疊分群 | 不支援 | 由後續分析模組執行 |

**自訂規則 R1（共同修課）** 使用標準 RDFS 階段的圖，以修課事實及可取得的型別識別不同人物及共同課程。以下為使用正式 URI 的 SPARQL 示意。

```sparql
PREFIX ex: <https://example.org/national-science/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
PREFIX aiiso: <http://purl.org/vocab/aiiso/schema#>
CONSTRUCT {
  ?a ex:sharedCourseWith ?b .
  ?b ex:sharedCourseWith ?a .
}
WHERE {
  ?a a foaf:Person ; ex:enrolledIn ?course .
  ?b a foaf:Person ; ex:enrolledIn ?course .
  ?course a aiiso:Course .
  FILTER (?a != ?b)
}
```

> R1 示意規則對修課端只檢查 `foaf:Person`，不要求原始 `ex:Student`。標準 RDFS 階段會由 `ex:enrolledIn` 的 `rdfs:domain ex:Student` 補出學生型別；即時分析若原始資料缺少 `ex:Student`，由驗證列為資料問題，不直接視為 R1 成立。

**自訂規則 R2（共同社團）** 從同一 `foaf:Group` 的 `foaf:member` 配對已確認為人物的不同成員，產生 `ex:sharedCommunityWith`。R1、R2 均寫入兩個方向的三元組，比較表以無序人物配對及關係類型計一次，並保存每門共同課程或每個共同社團的證據。好友與血緣的既有來源定義見第 4 章。

<a id="sec-10-3"></a>

### 10.3 推理工作流程、資料保存與來源追蹤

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

**需求 RDFS-03** — 原始 RDF 以原始版本保存。已完成的推理工作使用獨立 RDF 圖或等效版本化儲存區保存實際結果，可依資料、Schema 及規則版本回查。既有關係查看繼續即時計算。詳見 [ADR-0005](../docs/adr/0005-persist-completed-inference-runs.md)。

| 資料層 | 內容 |
| --- | --- |
| 原始資料 A | 生成或匯入的實體、屬性、關係事實 |
| Schema S | 專案公理及本次載入的外部 Schema |
| 標準推理新增 I | `closure_RDFS(A ∪ S) − (A ∪ S)`；完整閉包另可查閱 |
| 規則新增 J | 自訂規則新產生、先前閉包尚未包含的三元組 |
| 後續推理新增 K | 對含 J 的圖再進行 RDFS 推理後新增的事實 |
| 分析輸入 | 依實驗設定選取原始與各推理層的領域事實；不直接將全部 Schema 元資料轉成脈絡 |

RDFS 閉包可能含 `rdf:Property`、`rdfs:Resource` 等通用型別及 Schema 推理結果。分別報告完整新增三元組數與領域新增事實數。每筆事實顯示原始、標準 RDFS、自訂規則或規則後 RDFS 的來源階段。R1、R2 顯示所有共同課程或社團證據。標準 RDFS 以驗收案例示範所用公理與預期推得事實。

第一輪流程依序執行標準閉包、一輪 R1／R2 規則及規則後的標準閉包。只要 RDF 可讀且指定版本可取得，原始資料驗證有發現時仍允許執行，並保存並列的原始驗證與推理結果。若日後引入會互相觸發的規則，再定義聯合迭代與終止條件。

每次推理工作至少保存資料集 ID／版本、Schema ID／版本及外部依賴、引擎及版本、推理模式、規則版本、分析詞彙白名單、開始及完成時間、狀態、三元組統計、結果位置。失敗或取消不可發布為完整結果。相同輸入、Schema、規則及引擎設定應重現等價 RDF 圖；不要求 Turtle 文字排序相同。

<a id="sec-10-4"></a>

### 10.4 推理結果介面與驗收案例（MVP）

**需求 RDFS-04：** 研究者選擇資料集、Schema 版本與模式（僅標準 RDFS／RDFS 加自訂規則），送出背景工作。Vue 顯示執行狀態、原始及新增三元組數、來源分類與三元組清單；可依實體、Property、來源查詢。FastAPI 負責工作管理、結果查詢及取消；實際路徑見 [`backend/app/http/inference_routes.py`](../backend/app/http/inference_routes.py)。初期可使用版本化 Turtle 檔案而非完整 Ontology 編輯器；本體階層視覺化列為後續功能。

選擇「僅標準 RDFS」時，同一工作提供 S0、S1 比較。選擇「RDFS 加自訂規則」時，同一工作提供 S0、S1、S2 比較，三組使用同一資料版本及 Schema 版本。

採用 [Section 1 §6.4 的原始 RDF](./Section1_資料集與資料產生器_原文擷取_v0.5.md#dataset-6-4)，以本節的正式 URI、[公理](#sec-10-1)與[自訂規則](#sec-10-2)執行。下表列出正式語意下的驗收結果。

| 驗收 ID | 測試內容 | 預期結果 |
| --- | --- | --- |
| RDFS-T01 | B 為 Student；子類別推理 | B 為 `foaf:Person` |
| RDFS-T02 | A 修課、T 授課；Domain／Range | A 為 Student、T 為 Teacher，兩者皆為 Person，Course1 為 Course |
| RDFS-T03 | A 與 B 是親兄弟姊妹 | 推得 `ex:bloodRelatedTo`、`ex:biologicalKinshipWith`、`ex:personRelation` |
| RDFS-T04 | 只執行標準 RDFS | 不會因共同修課或同社團自動生成 R1、R2；不自動補好友或逆向關係 |
| RDFS-T05 | 開啟 R1／R2 自訂規則 | A、B 的 R1、R2 各有雙向三元組、各計一個配對並顯示證據，排除只授課的 T 與自我配對 |
| RDFS-T06 | 再做標準推理 | 由新增的 R1、R2 推得 `ex:sharedParticipationWith` 及 `ex:personRelation`，同一事實只計一次 |
| RDFS-T07 | 檢查原始／推理資料 | 原始 RDF 未改寫；已有三元組不計為新增；重跑圖等價 |
| RDFS-T08 | 固定 R1–R4 計權重 | A、B 有 R1、R2、R4，權重 1+2+5=8，距離 1/8；不另加手足與親屬上位權重（不含頻率） |
| RDFS-T09 | 原始與推理來源切換 | 固定名單及欄位，各組只讀本組 RDF。A 的學生身分與 A–B 的血緣在 S1 出現，R1、R2 在 S2 出現。原始關係方向照既有規格 |
| RDFS-T10 | Domain／Range 與資料驗證 | 即使原始圖缺少 A 的學生標記，工作仍完成並保留原始驗證發現和推得的學生型別 |

以上為正式 URI 與公理的驗收預期。實際資料及結果見 [第一輪驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)。T08 為固定分析層級及權重的相容性案例。

<a id="sec-11"></a>

## 11. 推理資料與 Formal Context／Relational Context 整合

**需求 RDFS-05：** 在不破壞既有三張形式及三張關係脈絡的前提下，提供分析來源設定：原始 RDF、原始＋標準 RDFS 推理、原始＋RDFS＋自訂規則及後續推理。第一輪的固定脈絡比較隨推理結果一併保存；階段權重與階段社群比較由已保存的推理工作即時重建，回應附資料集、Schema 及規則版本。獨立保存的分析產物另有正式權重實驗，保存階段、資料版本、Schema、規則及權重版本。

- 比較前固定人物、課程、社團的物件集合與屬性欄位（或明確另報推理發現新物件的實驗）；避免把物件集合改變誤認為推理新增屬性的效果。
- Formal Context 可從選定的領域類型取得二元屬性；通用 `foaf:Person` 若對全部人物皆為真，可能不提供區分能力，可作為控制案例，不必強制作為正式特徵。
- 修課、授課及成員脈絡沿用既有方向。第一輪以對照表呈現人物身分和人物配對的 R1–R4，需要完整的人物 × 人物關係脈絡時，依 [Section 4 §3.8](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-8) 從同一份配對判讀展開四張表。
- 每組格值只讀本組 RDF。原始 RDF 若僅有親兄弟姊妹三元組，S0 的 R4 為 `0`，S1 推得 `ex:bloodRelatedTo` 時才改為 `1`。即時查看使用獨立的推導流程。
- 合成資料中 0 表示在選定輸入圖中未取得對應事實，不等於 RDF 開放世界語意下已證明為假；真實資料的未知值處理另議。
- FCA／RCA 可比較概念數、extent／intent、候選社群及品質變化；權重仍由距離模組另行處理，不能直接宣稱標準 RCA 支援加權。

原始產生器若早已完整宣告 `foaf:Person` 及學生、教師型別，RDFS 可能不增加這部分領域事實；此結果應如實記錄，不為增加推理數量而刪改既有資料。缺少型別的案例是獨立測試，不代表改變正式生成假設。

<a id="sec-12"></a>

## 12. RDFS 推理對照實驗與研究流程

<a id="sec-12-1"></a>

### 12.1 候選研究流程

端到端流程及 RCA 縮放見 [Section 6 §4.1](./Section6_FCA與RCA整合_原文開發文件_v0.5.md#s4-1)。本節的推理工作與分析來源規定見 [第 10–11 節](#sec-10)。

<a id="sec-12-2"></a>

### 12.2 RDFS 推理的獨立對照實驗

本節獨立比較語意推理。E1–E5 權重及 RCA 對照見 [Section 5 §9.1](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-9-1)。

| 實驗 | 分析輸入 | 主要比較目的 |
| --- | --- | --- |
| S0 | 原始 RDF | 推理前基準 |
| S1 | 原始 RDF＋標準 RDFS 領域推理事實 | S1 對 S0：標準推理的增量影響 |
| S2 | S1＋共同修課、共同社團自訂規則及規則後 RDFS | 觀察自訂規則及後續 RDFS 新增的事實 |

第一輪使用兩份資料。獨立小案例依第 10.4 節驗證各階段的預期事實，另取一份固定種子、原樣保存的合成資料執行 S0–S2。同一項對照固定資料集版本、Schema、物件名單及比較欄位。

第一輪報告原始與新增事實、來源階段及脈絡表變動格數。若正常合成資料在 S1 的身分欄沒有變動，仍如實記錄。推理及格值結果見 [第一輪驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)，下游分群的實際對照見 [Section 5 §9.3](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-9-3)。

<a id="sec-13"></a>

## 13. 下次會議交付、驗收與待確認事項

本章僅擷取原文件中與 Ontology 語意建模及 RDFS 推理直接相關的條目；不是完整的全專案交付清單。

<a id="sec-13-1"></a>

### 13.1 最小交付及驗收條件（原第 8 章）

以 [RDFS-01–05](#sec-10) 驗收版本化 Schema、推理增量、來源、工作讀取與固定脈絡比較。結果與重跑條件見 [推理驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)。

<a id="sec-13-2"></a>

### 13.2 評估方向（原第 9.2 節）

比較固定種子合成資料及獨立案例的領域事實與脈絡變動格數。正式權重見 [Section 3 §6](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-6)，人物社群品質見 [Section 5 §9.2](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-9-2)。

<a id="sec-13-3"></a>

### 13.3 本文件已準備的討論材料（原第 10.1 節）

已備 [正式詞彙及公理](#sec-10-1)、[標準推理及自訂規則](#sec-10-2)、[固定格值比較](#sec-11) 與 [驗收紀錄](../.scratch/ontology-semantic-modeling/acceptance/issue-15-first-round-records.md)。

<a id="sec-13-4"></a>

### 13.4 待完成或確認事項（原第 10.2 節）

完整推理證明鏈、本體階層視覺化、Ontology 編輯器與推導 RDF 匯出留待後續。階段權重與階段社群比較由已保存的推理工作即時重建；正式權重實驗的主動保存與 JSON 下載見 [Section 3 §6](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-6)，非正式實驗的獨立比較保存與匯出仍留待後續，詳見 [開發規格](../.scratch/ontology-semantic-modeling/spec.md#後續範圍)。

<a id="sec-13-5"></a>

### 13.5 下次與教授討論的核心問題（原第 11 章）

跨模組研究議題及教授討論項目見 [Section 5 §11](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-11)。

<a id="sec-14"></a>

## 14. v0.5 相較 v0.4 的變更紀錄

v0.5 補入版本化 Schema、RDFS 工作、S0–S2 比較與獨立驗收。依 2026-12-04 訪談及實際驗收更新，整體變更見 [Section 5 歷史版本紀錄](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-12)。

2026-12-11 補充：明定現行資料 Schema 與正式推理 Schema 的分工，並說明固定脈絡比較隨推理結果保存、階段權重與階段社群比較即時重建，獨立分析產物以正式權重實驗為範圍。

## 銜接下一節

交付同一已完成工作的各階段圖、取得方式及支持事實。下一節以這些可追溯事實作為正式計權的依據。

[下一節・Section 3 多重關係建模與權重定義](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md)
