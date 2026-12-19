# Section 1｜資料集與資料產生器（v0.5 訪談整合版）

> 2026-12-11 規格整理。Section 1 負責合成資料、原始 RDF 快照及驗收資料。跨模組規格見各節連結。

本節從可重現的合成資料開始，說明如何保存原始 RDF，並準備後續驗收使用的固定案例。 研究範圍見[演算法交付總覽](./重疊社群發現演算法_獨立開發交付文件_v0.5.md)。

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
    - [7.3. RDFS 推理對照的資料交接](#dataset-7-3)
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

現有 RDF 重用 `foaf:Person`、`foaf:Group`、`aiiso:Course` 與 `foaf:member`，並採自訂身分詞彙 `ex:Student`、`ex:Teacher`，以及自訂關係 `ex:enrolledIn`、`ex:teachesCourse`。人物間好友與血緣分別使用 `rel:friendOf`、`ex:bloodRelatedTo`；R1、R2 由共同修課及共同社團事實推導，R3、R4 由生成器各自寫入。社群成員關係在 RDF 中由社群指向人物，於關係脈絡表中轉換為人物指向社群。完整對照及自訂原因見第 2.3 節與[現況盤點](../.scratch/dataset-generator/vocabulary-inventory.md)。本文在現有大學情境中使用「社團／社群」指 `foaf:Group` 實體；演算法產生的重疊社群是另一種分析結果，不直接等同於原始社團。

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
| RDF／RDFS Schema | 專案已有 [現行資料 Schema](../backend/app/ontology/schema.ttl) 與 [正式推理 Schema](../backend/app/ontology/standard-rdfs-v1.ttl)。本節另定獨立驗收用 Schema |
| 標準 RDFS 推理及推理結果比較 | 本節交付固定輸入與驗收條件，正式執行流程由推理模組負責 |
| 人物間關係與自訂規則 | 專案已有 R1、R2 推導及證據，R3、R4 各自生成 |
| 多重關係權重、頻率及距離分析 | 由下游分析模組使用，第 5–7 章保留資料需求與案例 |

三個 FCA 初始概念格分別由各自的形式脈絡建立。跨脈絡關係及其後續分析由 FCA／RCA 模組負責。

<a id="dataset-2-3"></a>

### 2.3. 現有 Ontology 與自訂關係規格（已確認）

資料產生器沿用既有實體詞彙與關係方向。現行詞彙與三種原始關係如下；命名空間、URI 及六張表的完整對照見 [現況盤點](../.scratch/dataset-generator/vocabulary-inventory.md)。

| 實體／身分 | RDF 詞彙 |
| --- | --- |
| 人物 | `foaf:Person` |
| 學生 | `ex:Student`（`foaf:Person` 子類別） |
| 教師 | `ex:Teacher`（`foaf:Person` 子類別） |
| 課程 | `aiiso:Course` |
| 社團 | `foaf:Group` |

| 原始關係 | RDF Property | RDF 方向 | 關係脈絡表 |
| --- | --- | --- | --- |
| 選課 | `ex:enrolledIn` | 學生 → 課程 | 人物 × 課程 |
| 授課 | `ex:teachesCourse` | 教師 → 課程 | 人物 × 課程 |
| 社團成員 | `foaf:member` | 社團 → 人物 | 人物 × 社團（讀取時轉向） |

FOAF 與 AIISO 提供人物、社團及課程實體，但沒有直接表達選課與授課的屬性，因此沿用 `ex:` 命名空間定義 `ex:enrolledIn` 與 `ex:teachesCourse`。社團成員重用 `foaf:member`，不另建反向 Property；關係脈絡表讀取時轉向。人物間好友與血緣分別使用 `rel:friendOf`、`ex:bloodRelatedTo`，R1 共同修課與 R2 共同社團由原始事實推導，證據回指課程與社團。正式推理公理見 [Section 2 §10.1](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-1)。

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

正式分析關係與權重由 [Section 3 §3](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-3) 定義。資料端保留原始關係及來源，讓下游可依實際採用的關係層級取得證據。

<a id="dataset-3-2"></a>

### 3.2. Ontology 詞彙、語意分類與關係階層

正式 URI 與語意階層見 [Section 2 §4](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-4)。第 6.4 節保留原驗收用候選公理及其預期結果，以支援歷史驗收重跑。

<a id="dataset-3-3"></a>

### 3.3. RDF／RDFS 表示與關係推導

正式推理所使用的 RDF、RDFS 與關係推導規格見 [Section 2 §10.2](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-2)。資料端只交付原始快照及可追溯的生成資訊。

<a id="dataset-3-4"></a>

### 3.4. 對資料產生器、RDF 與 RCA 的影響

正式合成資料保留既有型別、關係方向及隨機生成策略。好友和一般血緣各自生成；生物學手足見[五人案例手足變體](../backend/tests/fixtures/aecommunity-sibling.ttl)，生物學親子見[正式推理驗收資料](../backend/tests/fixtures/rdfs-v05/standard-acceptance.ttl)。舊資料繼續載入既有快照，新增生成規則保留設定、種子及產生器版本。共同關係的推導見 [Section 2 §10.2](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-2)，事件資料按 [Section 4 §3.1](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-1) 獨立保存。

<a id="dataset-3-5"></a>

### 3.5. 標準 RDFS 推理與自訂關係推導（新增）

標準 RDFS 與 R1／R2 自訂規則由推理模組執行。輸入及分階段結果見 [Section 2 §10.2](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-2)。本節提供可獨立驗收兩者的 [固定資料](#dataset-6-4)。

<a id="dataset-4"></a>

## 4. RDF 資料與 Context 擴充

<a id="dataset-4-1"></a>

### 4.1. 本體重用與擴充的後續規劃

本體重用的範圍與歷史 Turtle 示例見 [Section 2 §9](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-9)。資料端保留既有 FOAF／AIISO 與自訂詞彙及關係方向；詞彙沿革見 [現況盤點](../.scratch/dataset-generator/vocabulary-inventory.md)。

<a id="dataset-4-2"></a>

### 4.2. 驗收用 RDFS Schema 與正式推理範圍

[第 6.4 節](#dataset-6-4) 保留可重跑的歷史驗收 Schema 與預期結果。正式推理的公理及資料驗證分工見 [Section 2 §10.1](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-1)。

<a id="dataset-4-3"></a>

### 4.3. 版本交接、資料保存與來源追蹤

**資料重現。** 保存產生器版本、完整生成設定、隨機種子、命名資源版本及原始 RDF 快照。使用相同的生成版本與參數時，以實體、名稱、屬性、關係和 URI 的 RDF 圖等價性驗收。舊資料直接使用已保存的 RDF，缺少的歷史資訊標示未知。

**推理交接。** 每次交接記錄資料集 ID、原始 RDF 快照版本及當次使用的 Schema 版本。推理結果回指同一組識別。研究者可對同一份 RDF 快照選用不同 Schema 分別執行。推理工作及結果保存見 [Section 2 §10.3](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-3)。

<a id="dataset-4-4"></a>

### 4.4. 推理資料與 Formal Context／Relational Context 整合（新增）

本節提供原始快照及 [缺型別驗收資料](#dataset-6-4)。正式合成資料維持既有型別宣告。若推理前後的型別沒有變化，保留該結果。固定脈絡格值比較見 [Section 2 §11](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-11)，RCA 交接見 [Section 4 §3.8](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-8)。

<a id="dataset-5"></a>

## 5. 關係權重與互動頻率資料設定

<a id="dataset-5-1"></a>

### 5.1. 權重設定方式

原始 RDF 快照可搭配不同權重版本。正式權重與版本規格見 [Section 3 §6](./Section3_多重關係建模與權重定義_原文擷取_v0.5.md#section-6)。

<a id="dataset-5-2"></a>

### 5.2. 關係資料與頻率定義

同一原始 RDF 快照可搭配多份互動事件資料。事件欄位、觀察涵蓋與頻率距離見 [Section 4 §3.1](./Section4_多重關係資料模型_原文擷取版_v0.5.md#model-3-1)。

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

五人案例的完整距離矩陣見 [Section 5 §6.2](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-6-2)，使用 [本節提供的固定 RDF](#dataset-6-1)。

<a id="dataset-6-3"></a>

### 6.3. 初步分群方法與預期結果（測試案例參考）

資料驗收核對 A、B、C 與 C、D、E 兩組預期社群，C 為共同成員。分群門檻、演算法及結果見 [Section 5 §6.3](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-6-3)。

<a id="dataset-6-4"></a>

### 6.4. 獨立 RDFS 驗收資料與預期結果

> 原文來源：v0.5 原第 4.12 節。

本節保留早期獨立案例的固定 Schema 與對應預期結果，便於核對 [已保存的驗收資料](../backend/tests/fixtures/rdfs-v05/README.md)。第一輪正式推理使用 [Section 2 §10.1](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-1) 的公理，同一份手工 RDF 可另用來驗證正式版本。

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

將下列公理及屬性作為固定的 v0.5 驗收用 Schema，以獨立檔案與版本識別。詞彙 URI 與 [Section 2 §10.1](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-10-1) 的正式推理 Schema 相同，但本驗收 Schema 只保留驗收所需的子類別、子屬性及 `rdfs:domain`／`rdfs:range` 公理（修課限定 `ex:Student`、授課限定 `ex:Teacher`），未載入 `rel:friendOf rdfs:subPropertyOf foaf:knows` 等外部公理與詞彙標籤；現行資料 Schema 的 `owl:SymmetricProperty` 宣告也不在本次推理的兩份 Schema 內。兩份 Schema 不混用，避免公理衝突。

```turtle
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
@prefix rel: <http://purl.org/vocab/relationship/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:Student a rdfs:Class ; rdfs:subClassOf foaf:Person .
ex:Teacher a rdfs:Class ; rdfs:subClassOf foaf:Person .
ex:enrolledIn a rdf:Property ; rdfs:domain ex:Student ; rdfs:range aiiso:Course .
ex:teachesCourse a rdf:Property ; rdfs:domain ex:Teacher ; rdfs:range aiiso:Course .

ex:personRelation a rdf:Property ; rdfs:domain foaf:Person ; rdfs:range foaf:Person .
ex:sharedParticipationWith rdfs:subPropertyOf ex:personRelation .
ex:socialRelationshipWith rdfs:subPropertyOf ex:personRelation .
ex:biologicalKinshipWith rdfs:subPropertyOf ex:personRelation .
ex:sharedCourseWith rdfs:subPropertyOf ex:sharedParticipationWith .
ex:sharedCommunityWith rdfs:subPropertyOf ex:sharedParticipationWith .
rel:friendOf rdfs:subPropertyOf ex:socialRelationshipWith .
ex:bloodRelatedTo rdfs:subPropertyOf ex:biologicalKinshipWith .
ex:biologicalSiblingOf rdfs:subPropertyOf ex:bloodRelatedTo .
ex:biologicalParentOf rdfs:subPropertyOf ex:bloodRelatedTo .
```

**分階段預期結果**

| 驗收 ID | 測試內容 | 預期結果 |
| --- | --- | --- |
| RDFS-T01 | B 為 Student；子類別推理 | B 為 `foaf:Person` |
| RDFS-T02 | A 修課、T 授課；Domain／Range | A 為 Student、T 為 Teacher，兩者皆為 Person，Course1 為 Course |
| RDFS-T03 | A 對 B 為生物學手足 | 推得 `bloodRelatedTo`、`biologicalKinshipWith`、`personRelation` |
| RDFS-T04 | 只執行標準 RDFS | 不會因共同修課或同社團自動生成 R1、R2；不自動補好友或逆向關係 |
| RDFS-T05 | 開啟 R1／R2 自訂規則 | A、B 形成共同修課與共同社團關係，證據分別為 Course1 與 Group1。授課者 T 及自我配對不出現在兩種關係中 |
| RDFS-T06 | 再做標準推理 | 由新增的 R1、R2 推得 `sharedParticipationWith` 及上位 `personRelation`。A 指向 B 的 `personRelation` 已由手足推得時，仍只在最初新增的階段計一次 |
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

資料端驗收重現性與原始 RDF／脈絡資料的一致性，見 [Section 1 開發規格](../.scratch/dataset-generator/spec.md#驗收條件)。研究實驗的品質指標見 [Section 5 §9.2](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-9-2)。

<a id="dataset-7-3"></a>

### 7.3. RDFS 推理對照的資料交接

本節提供 [獨立 RDFS 驗收資料](#dataset-6-4)，用於核對缺型別的原始圖與推理差異。推理的獨立事實與格值比較見 [Section 2 §12.2](./Section2_Ontology語意建模_原文擷取_v0.5.md#sec-12-2)，人物社群的下游對照見 [Section 5 §9.3](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-9-3)。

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

會議行動項目見 [Section 5 §10.2](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-10-2)。本節驗收原始資料重現、快照交接與固定測試資料，見 [第 8 節](#dataset-8)。

<a id="dataset-9-3"></a>

### 9.3. 下次與教授討論的核心問題

研究會議待確認事項見 [Section 5 §11](./Section5_多重關係重疊社群發現_下次會議交付文件_v0.5_含目錄.md#sec-11)。正式合成資料及缺型別驗收資料的分工見 [第 6.4 節](#dataset-6-4)。

## Section 1 交付核對清單

- [ ] 確認合成命名、六類可變屬性、既有三類實體、三種原始關係、六張脈絡表與舊資料相容。
- [ ] 確認原始 RDF 可重現、有快照版本，並以資料集 ID、快照版本及當次 Schema 版本完成可追溯交接。
- [ ] 確認兩份獨立驗收資料可取用。原始檢查與推理各自有預期結果，推理輸出按階段核對必須與不得出現的事實。

## 銜接下一節

交付原始 RDF、資料集 ID、快照版本、本次指定的 Schema 版本資訊與兩組固定驗收資料。下一節使用這些輸入建立並驗收推理工作。

[下一節・Section 2 Ontology 語意建模](./Section2_Ontology語意建模_原文擷取_v0.5.md)
