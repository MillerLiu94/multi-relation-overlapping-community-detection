# Ontology 語意建模：獨立開發規格（v0.5）

> 來源：《多重關係之重疊社群發現：研究進度與後續方法規劃》v0.5（2026-12-02）。
>
> 擷取說明：延續 v0.4 獨立文件第 1–9 章，收錄原第 2.1、2.3、4.1–4.12、7.1、7.4、9.3、12.3 節及第 2.2、8、9.2、10、11 章相關條目。原第 5、6 章的完整距離公式與分群案例不收錄。2026-12-04 依訪談更新第一輪開發內容，保留標示為原文示例的歷史 Turtle 與教授討論題。
>
> 狀態說明：第一輪 Schema、推理工作與 S0–S2 對照範圍依研究者的 Q1–Q15 回覆更新。開發與驗收依第 4、10–12 章及[專案規格](../.scratch/ontology-semantic-modeling/spec.md)，決策依據見[訪談紀錄](../.scratch/ontology-semantic-modeling/discussion.md)。教授審閱、系統實作與正式實驗結果仍待完成。

## 本次更新摘要（編輯整理）

| 變更 | 本文件位置 |
| --- | --- |
| 更新現行功能狀態與 Ontology 定位 | 第 1、2、9 章 |
| 新增 RDFS-01～04 與 RDFS-T01～T10 | 第 10 章 |
| 新增 RDFS-05、三種 Context 來源模式 | 第 11 章 |
| 新增 S0–S2 對照實驗與更新研究流程 | 第 12 章 |
| 更新交付、驗收、待確認事項及原版變更紀錄 | 第 13、14 章 |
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

現有 RDF 重用 `foaf:Person`、`foaf:Group`、`aiiso:Course` 與 `foaf:member`，並採自訂身分詞彙 `ex:Student`、`ex:Teacher`，以及自訂關係 `ex:enrolledIn`、`ex:teachesCourse`。社群成員關係在 RDF 中由社群指向人物，於關係脈絡表中轉換為人物指向社群。完整對照及自訂原因見第 1.2 節。本文在現有大學情境中使用「社團／社群」指 `foaf:Group` 實體；演算法產生的重疊社群是另一種分析結果，不直接等同於原始社團。

<a id="sec-1-2"></a>

### 1.2 現有 Ontology 與自訂關係規格（已確認）

資訊來源：研究者於 2026-11-26 補充的現行資料模型。以下為已確認的專案規格，不代表已直接檢查程式碼或完整 RDF／RDFS Schema。

**現有實體及身分詞彙**

| 實體／身分 | RDF 詞彙 | 來源 | 用途 |
| --- | --- | --- | --- |
| 人物 | `foaf:Person` | FOAF | 描述人物實體 |
| 社群（原始社團） | `foaf:Group` | FOAF | 描述社群或社團實體 |
| 課程 | `aiiso:Course` | AIISO | 描述課程實體 |
| 學生 | `ex:Student` | 專案自訂 | 標記學生身分 |
| 教師 | `ex:Teacher` | 專案自訂 | 標記教師身分 |

學生與教師可為同一人物的兩種身分。現行 Schema 已宣告兩者為 `foaf:Person` 的子類別，`ex:` 的完整命名空間為 `https://example.org/national-science/`。第一輪會以新版 Schema 加入第 10.1 節的修課與授課身分推理。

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

| 功能 | 目前狀態 |
| --- | --- |
| 資料產生器及隨機種子設定 | 已有基礎功能 |
| RDF 資料生成、保存、載入 | 已有基礎功能 |
| 三張形式脈絡表及三張關係脈絡表 | 已有基礎功能 |
| 資料驗證、版本及歷史紀錄 | 已有基礎功能 |
| FCA 初始概念格及概念清單 | 已有基礎功能 |
| FCA 背景計算、取消及歷史結果 | 已有基礎功能 |
| RDFS Schema 定義 | 已有現行 Schema，新版身分公理與上位關係待開發 |
| 標準 RDFS 推理及推理結果比較 | 已有獨立驗收案例，正式推理工作與比較介面待開發及驗證 |
| 人物間關係 Ontology 與自訂規則推導 | 已有即時查看和歷史版本重算，納入推理工作的流程待開發 |
| RCA 關係縮放、迭代及收斂 | 待研究與開發 |
| 多重關係權重、頻率及距離分析 | 待研究與開發 |

目前三個 FCA 初始概念格仍分別由各自的形式脈絡建立。表中 Schema、驗收案例與即時查看狀態依本輪程式碼盤點更新，其餘狀態沿用原始規格。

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

初期先以四種人物間關係進行示範，不移除原本的人物、課程及社團脈絡。

| ID | 關係類型 | 關係定義／資料來源 | 示範權重 |
| --- | --- | --- | ---: |
| R1 | 共同修課 | 兩位人物修習同一門課，可由現有 RDF 推導 | 1 |
| R2 | 共同社團 | 兩位人物參與同一社團，可由現有 RDF 推導 | 2 |
| R3 | 好友 | 另行記錄或合成，不由共同修課直接推論 | 3 |
| R4 | 血緣 | 另行記錄或合成，不由其他關係直接推論 | 5 |

上述關係與權重均為討論用設定，並非教授已核定的正式數值。共同修課不一定等同於同班同學；血緣關係也不必然代表親密度較高。權重僅為研究模型假設，需要說明設定依據並進行敏感度分析。

<a id="sec-4"></a>

## 4. Ontology 詞彙、語意分類與關係階層

第一輪沿用現行 R1–R4 詞彙，並重用 `ex:enrolledIn`、`ex:teachesCourse` 和 `foaf:member`。專案的 `ex:` 命名空間為 `https://example.org/national-science/`，`rel:` 為 `http://purl.org/vocab/relationship/`。

| 關係類型 | RDF Property | 直接上位關係 | 來源與方向 |
| --- | --- | --- | --- |
| 共同修課（R1） | `ex:sharedCourseWith` | 共同參與 `ex:sharedParticipationWith` | 由共同修習同一課程推導，對稱 |
| 共同社團（R2） | `ex:sharedCommunityWith` | 共同參與 `ex:sharedParticipationWith` | 由共同社團成員推導，對稱 |
| 好友（R3） | `rel:friendOf` | 社會關係 `ex:socialRelationshipWith`、相識 `foaf:knows` | 另行記錄或生成，對稱 |
| 血緣（R4） | `ex:bloodRelatedTo` | 生物學親屬 `ex:biologicalKinshipWith` | 由獨立血緣事實或生物學親屬細分類支持，對稱 |
| 生物學手足 | `ex:biologicalSiblingOf` | 血緣 `ex:bloodRelatedTo` | 另行記錄，對稱 |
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
    R4 --> K1[生物學手足 延伸]
    R4 --> K2[生物學親子 延伸]
```

RDFS 公理由子關係指向圖中的上位關係，使用 `rdfs:subPropertyOf`。共同參與、社會關係及生物學親屬的共同上位為 `ex:personRelation`，其兩端皆可推得 `foaf:Person`。查詢共同修課直接使用 R1。好友另有 `foaf:knows` 作為上位關係。

<a id="sec-5"></a>

## 5. RDF／RDFS 表示與關係推導

以下保留原文候選 Turtle 與實例，供追溯 v0.5 原案。第一輪開發與驗收採第 4、10.1 節的現行 URI 和已確認公理。

```turtle
@prefix ex: <https://example.org/university/> .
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

<a id="sec-6"></a>

## 6. 語意階層與權重計算的整合

<a id="sec-6-1"></a>

### 6.1 權重設定方式

初期建議將權重存於可版本化的實驗設定，依 RDF Property URI 或穩定的關係類型 ID 對應數值；原始 RDF 不需要因不同權重實驗而重新生成。若需要以 RDF 保存預設權重或實驗設定，也可定義專案自訂的 `ex:defaultWeight` 等詞彙，但 RDFS 不會因此自動計算或繼承權重。

| 層次 | 保存內容 |
| --- | --- |
| Ontology／Schema | 關係定義、URI、階層與語意版本 |
| RDF 資料集 | 人物、關係事實、來源與必要觀察紀錄 |
| 實驗設定 | 關係選取規則、權重、頻率函數、去重策略及版本 |
| 實驗結果 | 距離、社群、評估結果與所使用的資料／設定版本 |

<a id="sec-6-2"></a>

### 6.2 上位關係是否重複加權？

假設 A、B 同時共同修課與具有生物學手足關係。RDFS 可由手足推論血緣，但兩者可能是同一事實的不同抽象層級，不能未經確認就視為兩項獨立關係。

以下是獨立於原文件第 5、6 章（本文件未收錄）的延伸測試，臨時假設共同修課權重為 1、生物學手足為 5、一般血緣為 4。原有 R4 血緣權重 5 不變。

| 方式 | 納入計算的關係 | 距離（不含頻率） |
| --- | --- | ---: |
| 僅計入具體關係 | 共同修課 1 ＋ 生物學手足 5 | 1/6 ≈ 0.167 |
| 上下位皆計入 | 共同修課 1 ＋ 生物學手足 5 ＋ 推論血緣 4 | 1/10 = 0.100 |

第二種方式可能重複量化同一親屬事實，使距離偏短。初期可比較以下策略：

| 策略 | 做法 | 取捨 |
| --- | --- | --- |
| 固定分析層級（初期建議） | 將關係映射至 R1–R4，每個人物配對每種關係僅計一次 | 容易驗證；暫時不表達血緣細分類型的強度差異 |
| 最具體關係 | 每項事實只使用最具體的關係權重，不重複加入其上位關係 | 語意較細；須處理多重階層及事實來源 |
| 階層式聚合 | 另行定義上位與下位關係的強度聚合規則 | 較彈性，但需要額外假設與驗證 |

初期建議採固定分析層級以維持原有四種關係實驗；若教授希望權重反映血緣細分類型，再討論最具體關係策略。無論採何種策略，RDF 可保留完整語意與推論來源，分析時再明確選取要計入的關係，不須刪除上位語意。

<a id="sec-7"></a>

## 7. 關係資料與頻率定義

每筆人物間的關係，建議至少保存來源人物、目標人物、關係類型、資料來源（原始／推導／合成）及必要的互動紀錄。

權重建議保存於實驗設定，以便在同一資料集上比較不同權重，而不必重新生成原始資料。互動頻率則應有明確的計算單位與觀察期間，例如同一個月內的互動次數；目前期間與互動事件定義尚未確認。

需要確認的語意：

- 同一對人物共同修習多門課，應視為一種關係，還是將門數納入關係強度？
- 共同修課、共同社團的數量是否可作為互動頻率的代理變數？兩者不能未經確認即視為實際互動次數。
- 好友、血緣關係存在但觀察期間未發生互動時，距離如何計算？
- 初期是否採用對稱關係？若日後加入父母與子女等方向性關係，須保留原始方向語意。

<a id="sec-8"></a>

## 8. 對資料產生器、RDF 與 RCA 的影響

- 保留現有三張形式脈絡及三張關係脈絡；視 RCA 方法新增人物 × 人物的關係脈絡。
- 共同修課、共同社團可分別由 `ex:enrolledIn` 和 `foaf:member` 推導，避免與原始資料不一致；`ex:teachesCourse` 保留原有授課語意，不將共同授課或師生關係自動視為共同修課。
- 好友與血緣沿用現有的獨立生成與事實來源。血緣可由生物學手足或親子事實推得，配對去重規格見第 4、10 章。
- 若需要保存每筆關係的頻率、來源等資訊，須設計可表示關係附加資訊的 RDF 模型，例如關係資源節點，具體詞彙待確認。一般 RDF 三元組不會直接帶有第四個權重或頻率欄位；可另外保存關係觀察資源並連結來源、目標、類型、期間及次數。
- 同一對人物共同修課多門或參與多個社團時，保留各項來源證據；初期二元距離每種關係僅計一次，不將共同課程數直接當成實際互動次數。
- 保存 Ontology／推導規則版本與分析用關係選取策略，避免 Schema 調整使舊實驗難以重現。
- RCA 初期仍可使用二元 Relational Context；是否納入上位關係、推導關係、權重或頻率，及如何處理關係縮放，需另外確認。不可直接假設標準二元 RCA 已支援加權關係。
- 資料驗證須檢查原始事實與推導關係的一致性、配對方向、重複計算及權重配置完整性。
- 新增生成規則時，保存完整設定、產生器版本與隨機種子；保留舊資料集，不應默默改變其語意。
- 目前先保留隨機生成策略；依興趣相似度生成關係屬於另一種資料生成假設，未經確認不納入本階段。

<a id="sec-9"></a>

## 9. 本體重用與擴充的後續規劃

選課、授課和社團成員是大學情境原有的跨實體關係。R1–R4 是供分析使用的人物間關係，固定分析層級與權重設定見第 6 章。

| 層次 | 現有基礎／後續處理 | 狀態 |
| --- | --- | --- |
| 既有詞彙 | 保留 FOAF、AIISO 與第 1.2 節既有自訂詞彙，不任意更名或修改外部本體 | 現行規格已確認 |
| 自訂詞彙 Schema | 以現行完整 URI 定義身分公理及人物間關係階層 | 第一輪公理已確認 |
| RDFS 推理 | 將原始 RDF 與指定版本 Schema 合併後求語意閉包，保存推理新增事實 | 第一輪規格已確認，待開發 |
| 關係推導 | 以標準 RDFS 階段的圖作為共同修課與共同社團規則的輸入 | 第一輪規格已確認 |
| 好友與血緣 | 使用現行詞彙，依既有資料生成或匯入事實，以及生物學親屬階層取得血緣 | 沿用現行設計 |
| 權重與頻率 | 對選定的分析關係設定實驗權重；頻率另定義事件與期間 | 待確認 |
| RCA | 保留現有三張形式脈絡及三張關係脈絡；若每種 R1–R4 各建一張人物 × 人物表，候選架構為 3 張形式脈絡、7 張關係脈絡 | 待確認，非已完成 |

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
| R1–R4 及生物學手足、親子 | 第 4 章的 `rdfs:subPropertyOf` 階層 | 由具體人物關係推得上位關係 |

交付包含版控的 Turtle Schema、詞彙對照、公理清單、外部依賴紀錄與推理測試資料。第一輪只載入研究需要的外部公理，逐項記錄來源及版本，包含 `rel:friendOf rdfs:subPropertyOf foaf:knows`。第 5、9 章的原文 Turtle 為歷史參考。

RDFS 的 `domain`／`range` 是推理公理而非輸入限制。若將一位原始資料僅標為教師的人放入修課關係，推理會增加學生型別，而不會自動報錯。是否符合資料產生規則，須由既有驗證程式另行檢查；學生與教師可兼具，不應直接把雙身分當成錯誤。原始型別缺失與明確違反生成規格應分開處理。

<a id="sec-10-2"></a>

### 10.2 標準 RDFS 推理與自訂關係推導

**需求 RDFS-02：** 提供可重現的標準 RDFS 推理工作，輸入固定版本的 RDF 資料集及 Schema，輸出閉包與新增三元組。候選後端為 RDFLib 搭配 OWL-RL 套件的 RDFS 語意模式（`RDFS_Semantics`）；不把 OWL RL 或自訂規則混稱為 RDFS。實際套件版本與執行方式待確認。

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
CONSTRUCT { ?a ex:sharedCourseWith ?b . }
WHERE {
  ?a a foaf:Person ; ex:enrolledIn ?course .
  ?b a foaf:Person ; ex:enrolledIn ?course .
  ?course a aiiso:Course .
  FILTER (?a != ?b)
}
```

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

**需求 RDFS-04：** 研究者選擇資料集、Schema 版本與模式（僅標準 RDFS／RDFS 加自訂規則），送出背景工作。Vue 顯示執行狀態、原始及新增三元組數、來源分類與三元組清單；可依實體、Property、來源查詢。FastAPI 負責工作管理、結果查詢及取消；實際 API 路徑待設計。初期可使用版本化 Turtle 檔案而非完整 Ontology 編輯器；本體階層視覺化列為後續功能。

選擇「僅標準 RDFS」時，同一工作提供 S0、S1 比較。選擇「RDFS 加自訂規則」時，同一工作提供 S0、S1、S2 比較，三組使用同一資料版本及 Schema 版本。

下列獨立測試資料刻意省略部分型別。驗收使用第 4、10.1 節已確認的公理和關係階層，以及第 10.2 節的自訂規則。

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix test: <https://example.org/national-science/test/rdfs-v05/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .

test:A ex:enrolledIn test:Course1 .
test:B a ex:Student ; ex:enrolledIn test:Course1 .
test:T ex:teachesCourse test:Course1 .
test:Group1 a foaf:Group ; foaf:member test:A, test:B .
test:A ex:biologicalSiblingOf test:B .
```

| 驗收 ID | 測試內容 | 預期結果 |
| --- | --- | --- |
| RDFS-T01 | B 為 Student；子類別推理 | B 為 `foaf:Person` |
| RDFS-T02 | A 修課、T 授課；Domain／Range | A 為 Student、T 為 Teacher，兩者皆為 Person，Course1 為 Course |
| RDFS-T03 | A 對 B 為生物學手足 | 推得 `ex:bloodRelatedTo`、`ex:biologicalKinshipWith`、`ex:personRelation` |
| RDFS-T04 | 只執行標準 RDFS | 不會因共同修課或同社團自動生成 R1、R2；不自動補好友或逆向關係 |
| RDFS-T05 | 開啟 R1／R2 自訂規則 | A、B 的 R1、R2 各有雙向三元組、各計一個配對並顯示證據，排除只授課的 T 與自我配對 |
| RDFS-T06 | 再做標準推理 | 由新增的 R1、R2 推得 `ex:sharedParticipationWith` 及 `ex:personRelation`，同一事實只計一次 |
| RDFS-T07 | 檢查原始／推理資料 | 原始 RDF 未改寫；已有三元組不計為新增；重跑圖等價 |
| RDFS-T08 | 固定 R1–R4 計權重 | A、B 有 R1、R2、R4，權重 1+2+5=8，距離 1/8；不另加手足與親屬上位權重（不含頻率） |
| RDFS-T09 | 原始與推理來源切換 | 固定名單及欄位，各組只讀本組 RDF。A 的學生身分與 A–B 的血緣在 S1 出現，R1、R2 在 S2 出現。原始關係方向照既有規格 |
| RDFS-T10 | Domain／Range 與資料驗證 | 即使原始圖缺少 A 的學生標記，工作仍完成並保留原始驗證發現和推得的學生型別 |

以上為第一輪工作流程待驗收的預期結果。既有獨立測試保存的是原候選 Schema 結果，新版驗收依正式 URI 和公理核對領域事實。T08 是固定關係與示範權重的相容性案例，S0–S2 第一輪對照量測見第 12.2 節。

<a id="sec-11"></a>

## 11. 推理資料與 Formal Context／Relational Context 整合

**需求 RDFS-05：** 在不破壞既有三張形式及三張關係脈絡的前提下，提供分析來源設定：原始 RDF、原始＋標準 RDFS 推理、原始＋RDFS＋自訂規則及後續推理。每次分析結果保存來源模式及 Schema／規則版本。

- 比較前固定人物、課程、社團的物件集合與屬性欄位（或明確另報推理發現新物件的實驗）；避免把物件集合改變誤認為推理新增屬性的效果。
- Formal Context 可從選定的領域類型取得二元屬性；通用 `foaf:Person` 若對全部人物皆為真，可能不提供區分能力，可作為控制案例，不必強制作為正式特徵。
- 修課、授課及成員脈絡沿用既有方向。第一輪以對照表呈現人物身分和人物配對的 R1–R4，完整的人物 × 人物關係脈絡表留待 RCA 設計時決定。
- 每組格值只讀本組 RDF。原始 RDF 若僅有生物學手足三元組，S0 的 R4 為 `0`，S1 推得 `ex:bloodRelatedTo` 時才改為 `1`。即時查看使用獨立的推導流程。
- 合成資料中 0 表示在選定輸入圖中未取得對應事實，不等於 RDF 開放世界語意下已證明為假；真實資料的未知值處理另議。
- FCA／RCA 可比較概念數、extent／intent、候選社群及品質變化；權重仍由距離模組另行處理，不能直接宣稱標準 RCA 支援加權。

原始產生器若早已完整宣告 `foaf:Person` 及學生、教師型別，RDFS 可能不增加這部分領域事實；此結果應如實記錄，不為增加推理數量而刪改既有資料。缺少型別的案例是獨立測試，不代表改變正式生成假設。

<a id="sec-12"></a>

## 12. RDFS 推理對照實驗與研究流程

<a id="sec-12-1"></a>

### 12.1 候選研究流程

```mermaid
flowchart TD
    A[資料產生器／RDF 資料集] --> V[原始資料驗證]
    O[RDFS Schema] --> R[標準 RDFS 推理]
    V --> R
    R --> Q[自訂規則推導及必要的再推理]
    V --> B[資料來源選取與脈絡表建立]
    R --> B
    Q --> B
    B --> C[三個 FCA 初始概念格]
    B --> D[人物多重關係與分析層級選取]
    D --> E[二元關係／權重／頻率距離計算]
    D --> F[RCA 關係縮放與迭代]
    C --> F
    B --> F
    F --> G[關係概念與候選社群]
    G --> H[整合距離條件與重疊分群]
    E --> H
    H --> I[2D 疊合圖／社群與距離查詢]
    H --> J[比較實驗及品質評估]
```

此為候選流程，RCA 與距離計算的具體整合方式未獲確認。知識圖譜的最終整合位置與研究用途另行討論。

<a id="sec-12-2"></a>

### 12.2 RDFS 推理的獨立對照實驗

保留原文件第 9.1 節（本文件未收錄） E1–E5 權重與 RCA 比較，另設語意推理實驗，避免把 RDFS、自訂規則、權重和 RCA 同時改變造成混淆。

| 實驗 | 分析輸入 | 主要比較目的 |
| --- | --- | --- |
| S0 | 原始 RDF | 推理前基準 |
| S1 | 原始 RDF＋標準 RDFS 領域推理事實 | S1 對 S0：標準推理的增量影響 |
| S2 | S1＋共同修課、共同社團自訂規則及規則後 RDFS | 觀察自訂規則及後續 RDFS 新增的事實 |

第一輪使用兩份資料。獨立小案例依第 10.4 節驗證各階段的預期事實，另取一份固定種子、原樣保存的合成資料執行 S0–S2。同一項對照固定資料集版本、Schema、物件名單及比較欄位。

第一輪報告原始與新增事實、來源階段及脈絡表變動格數。若正常合成資料在 S1 的身分欄沒有變動，仍如實記錄。分群成員與品質的比較留待以完整資料集執行後續實驗。

<a id="sec-13"></a>

## 13. 下次會議交付、驗收與待確認事項

本章僅擷取原文件中與 Ontology 語意建模及 RDFS 推理直接相關的條目；不是完整的全專案交付清單。

<a id="sec-13-1"></a>

### 13.1 最小交付及驗收條件（原第 8 章）

以下優先順序為本次整理提出的建議，不代表教授已核定之開發排程。

| 階段 | 功能 | 最小交付及驗收條件 |
| --- | --- | --- |
| 1 | Ontology 語意與關係規格 | 採用第 4 章確認的 R1–R4、既有 URI、關係階層及方向 |
| 1 | RDFS Schema（RDFS-01） | 保存獨立 Schema 版本及外部依賴，完成已確認的身分公理與關係階層 |
| 1 | 標準 RDFS 推理（RDFS-02） | 以固定版本 Schema 執行閉包，通過 T01–T04；與自訂規則明確區分 |
| 1 | 推理來源與結果保存（RDFS-03） | 保存原始驗證、固定版本與已完成的實際結果，重跑圖等價，通過 T07、T10 |
| 1 | 推理工作與結果瀏覽（RDFS-04） | 選擇資料、Schema、模式，一次工作取得對應的比較組別，檢視來源與 R1／R2 證據 |
| 1 | 多重關係建模 | 支援 R1–R4；R1、R2 的 RDF 各存雙向，分析按配對與類型各計一次，通過 T05–T06 |
| 1 | 脈絡比較（RDFS-05） | 固定物件與欄位，各組只讀本組 RDF，通過 T09，並以兩份資料完成第 12.2 節驗收 |
| 後續 | 分群實驗結果與版本保存 | 在完整資料集上比較分群結果，記錄公式、權重、頻率、門檻、演算法及各項輸入版本 |

<a id="sec-13-2"></a>

### 13.2 評估方向（原第 9.2 節）

| 評估項目 | 候選驗證方式 |
| --- | --- |
| 資料正確性 | RDF、脈絡表及推導關係一致性；檢查 `ex:enrolledIn`、`ex:teachesCourse` 的人物 → 課程方向，以及 `foaf:member` 的社群 → 人物方向與關係表轉置結果 |
| 語意正確性 | 手工驗證共同修課、共同社團及上位關係推導；確認好友、血緣不被錯誤推導 |
| 權重與語意整合 | 對照固定層級與上下位重複計入案例；比較權重與分析層級變化對距離、分群的影響 |
| RCA 貢獻 | 與不使用 RCA 的方法比較，檢查社群可解釋性與品質差異 |
| 效能與穩定性 | 比較不同資料規模、隨機種子、權重及門檻下的結果與執行時間 |

手工案例只能驗證方法是否符合預期，不能單獨證明演算法優越性。後續需要多組資料集及適當比較基準；是否匯入真實資料及如何取得社群標註，仍待確認。

<a id="sec-13-3"></a>

### 13.3 本文件已準備的討論材料（原第 10.1 節）

- [x] 已確認的 FOAF／AIISO／自訂詞彙、三種現有關係及 RDF／關係表方向對照，以及自訂原因說明。
- [x] 本體重用與擴充的候選 Schema 與後續規劃（文件示例，非實作成果）。
- [x] RDFS Schema 與標準推理、自訂規則區分、資料層與十組驗收案例。既有獨立案例供參考，新版工作流程依第 10.4 節驗收。
- [x] 推理結果介面、Context 來源切換與 S0–S2 對照實驗規劃。
- [x] 四種關係及候選權重設定表。
- [x] Ontology 語意分類、候選 RDF／RDFS Schema 及權重對應方式。
- [x] 上下位關係推論與重複加權的手算比較案例。

<a id="sec-13-4"></a>

### 13.4 待完成或確認事項（原第 10.2 節）

| 任務 | 建議負責人 | 期限／狀態 |
| --- | --- | --- |
| 建立版本化 Schema、固定實際使用的外部公理版本與推理引擎設定 | 研究者 | 第一輪開發 |
| 建立 RDFS 推理工作、結果查詢及 S0–S2 比較表 | 研究者 | 第一輪開發 |
| 審閱已確認的第一輪設計與其研究定位 | 研究者、教授 | 下次會議討論（建議） |
| 評估權重與頻率假設 | 研究者、教授 | 後續研究 |
| 確認 RCA 與分群的整合方式 | 研究者、教授 | 下次會議討論（建議） |
| 依正式 URI 和公理更新小案例驗收，另跑固定種子合成資料 | 研究者 | 第一輪驗收 |

<a id="sec-13-5"></a>

### 13.5 下次與教授討論的核心問題（原第 11 章）

以下保留原文提問供會議參考。研究者已確認的第一輪開發決策見第 4、10–12 章。

- 原問題 2：**Ontology 與關係模型：**現有 FOAF、AIISO 與自訂選課／授課關係已由研究者確認；後續是否延續本體重用與擴充方式，補足自訂詞彙 Schema，並以共同修課、共同社團、好友及血緣作為初期四種人物間分析關係？是否需引入其他既有本體詞彙？
- 原問題 3：**權重與語意：**權重是否由研究者依關係語意設定？是否需要文獻或其他依據？上下位關係應固定分析層級、選取最具體關係，或採其他方式聚合？
- 原問題 7：**RDFS 推理：**是否採用學生／教師子類別、修課／授課 Domain／Range 及人物關係階層作為初期公理？推理是資料前處理，還是需獨立量測其研究貢獻？
- 原問題 8：**推理結果使用：**是否同意分開比較原始 RDF、標準 RDFS、RDFS 加自訂規則，並依固定分析層級防止推理關係重複加權？

<a id="sec-14"></a>

## 14. v0.5 相較 v0.4 的變更紀錄

| 變更項目 | v0.4 | v0.5 |
| --- | --- | --- |
| RDFS Schema | 候選示例 | 研究者新增開發方向，定義 MVP 公理及交付物 |
| RDFS Reasoning | 提及上位關係推論 | 新增獨立標準推理工作、閉包與結果來源 |
| 自訂規則 | 共同修課／社團推導概念 | 明確區分標準推理與 SPARQL／Python 規則，補上候選執行順序 |
| 資料與介面 | 基礎版本保存 | 增加原始／推理資料分離、工作及結果瀏覽、Context 來源模式 |
| 驗收及實驗 | 語意正確性與 E1–E5 | 增加 RDFS-T01–T10、S0–S2，保留原有公式、案例及實驗 |
| 決議 | Ontology 擴充待確認 | 研究者提出 RDFS 方向；教授是否同意、具體公理與最新程式進度仍待確認 |

**第一輪交付重點**為版控 Schema、可回查的推理工作，以及固定名單與欄位的 S0–S2 比較。先以獨立小案例驗收，再以固定種子的合成資料報告新增事實和變動格值。權重、頻率、RCA 與分群效果在後續研究處理。
