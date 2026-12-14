# 現有詞彙與 Schema 盤點

盤點日期：2026-11-26。定位：目前程式的使用事實，供 DS-02 對照；不是新增設計或外部本體語意查證。

已讀根目錄 `CONTEXT.md`、本目錄 `spec.md`、`.scratch/rdf-formal-context/spec.md` 與 `.scratch/relational-context-validation-fca/spec.md`；以下以程式為準。Ticket01 的數量設定驗收見該票完成記錄；本次依 Ticket03 及使用者後續要求，核對產生器 `1.3.1` 依社團類型與主題命名的現況。本盤點不代表外部詞彙語意已查核。

## 命名空間

| 前綴 | 完整命名空間 | 程式來源 |
| --- | --- | --- |
| `foaf:` | `http://xmlns.com/foaf/0.1/` | `backend/app/generation/vocabulary.py` 的 `FOAF` |
| `aiiso:` | `http://purl.org/vocab/aiiso/schema#` | `backend/app/generation/vocabulary.py` 的 `AIISO` |
| `ex:` | `https://example.org/national-science/` | `backend/app/generation/vocabulary.py` 的 `EX` |
| `rel:` | `http://purl.org/vocab/relationship/` | `backend/app/ontology/friends.py` 的 `FRIEND_OF`；`backend/app/ontology/schema.ttl`、`backend/app/ontology/standard-rdfs-v1.ttl` |
| `rdf:` | `http://www.w3.org/1999/02/22-rdf-syntax-ns#` | `backend/app/generation/generator.py` 匯入的 RDFLib `RDF`、`generate_rdf` 使用的 `RDF.type` |

`backend/app/generation/generator.py` 的 `generate_rdf` 明確綁定 `foaf`、`aiiso`、`ex` 三個前綴，並使用 `rdf:type` 寫入物件型別與身分；RDF 命名空間由 RDFLib 提供。前綴綁定本身不等於 Schema 宣告。

## 實體與身分

| 領域概念 | 程式使用的型別 URI | 物件 URI 形式 | 程式來源 |
| --- | --- | --- | --- |
| 人物 | `foaf:Person` | `ex:person/0001` 起 | `backend/app/generation/generator.py` 的 `generate_rdf` |
| 學生身分 | `ex:Student`，附加在同一人物 | 沿用人物 URI | `backend/app/generation/vocabulary.py` 的 `STUDENT`；`generator.py` 的 `generate_rdf` |
| 教師身分 | `ex:Teacher`，附加在同一人物 | 沿用人物 URI | `backend/app/generation/vocabulary.py` 的 `TEACHER`；`generator.py` 的 `generate_rdf` |
| 課程 | `aiiso:Course` | `ex:course/0001` 起 | `backend/app/generation/generator.py` 的 `generate_rdf` |
| 社團 | `foaf:Group`（常數 `COMMUNITY`） | `ex:community/0001` 起 | `backend/app/generation/vocabulary.py` 的 `COMMUNITY`；`generator.py` 的 `generate_rdf` |

人物可同時具學生與教師身分；`backend/app/generation/generator.py` 的 `generate_rdf` 直接寫入各個 `rdf:type`，未靠類別階層推論補齊人物型別。人物、課程、社團三種物件類型的互斥限制由 `backend/app/validation/checks.py` 的 `KINDS`、`validate` 檢查。

## 屬性 URI 與值的表示

以下縮寫皆依上述完整命名空間展開；屬性常數與候選值由 `backend/app/generation/vocabulary.py` 定義，六類設定欄位與屬性的對照見 `backend/app/generation/generator.py` 的 `PREDICATES`。

| 適用物件／用途 | 屬性 URI | 目前值的種類與數量 | 程式來源 |
| --- | --- | --- | --- |
| 各類物件名稱 | `foaf:name` | 每個新物件恰一個 Literal；人物名稱帶 `zh` 語言標籤，課程／社團名稱不帶語言標籤 | `backend/app/generation/generator.py` 的 `generate_rdf`；`course_names.py` 的 `assign_course_names`；`community_names.py` 的 `assign_community_names` |
| 人物興趣 | `foaf:topic_interest` | `ex:value/{選項}` URI；預設 1–3 個 | `backend/app/generation/vocabulary.py` 的 `INTEREST`；`config.py` 的 `GenerationConfig.attributes` |
| 人物專長 | `ex:expertise` | `ex:value/{選項}` URI；預設 1–2 個 | `backend/app/generation/vocabulary.py` 的 `EXPERTISE`；`config.py` 的 `GenerationConfig.attributes` |
| 課程領域 | `ex:field` | `ex:value/{選項}` URI；預設 1–2 個 | `backend/app/generation/vocabulary.py` 的 `FIELD`；`config.py` 的 `GenerationConfig.attributes` |
| 課程難度 | `ex:difficulty` | `ex:初級`、`ex:中級`、`ex:高級` URI；生成時恰一個 | `backend/app/generation/vocabulary.py` 的 `DIFFICULTY`；`generator.py` 的 `generate_rdf` |
| 課程教學型態 | `ex:teachingMethod` | `ex:value/{選項}` URI；預設 1–2 個 | `backend/app/generation/vocabulary.py` 的 `TEACHING_METHOD`；`config.py` 的 `GenerationConfig.attributes` |
| 社團類型 | `ex:communityType` | `ex:研究團隊`、`ex:興趣社團` URI；生成時恰一個 | `backend/app/generation/vocabulary.py` 的 `COMMUNITY_TYPE`；`generator.py` 的 `generate_rdf` |
| 社團主題 | `ex:theme` | `ex:value/{選項}` URI；預設 1–2 個 | `backend/app/generation/vocabulary.py` 的 `THEME`；`config.py` 的 `GenerationConfig.attributes` |
| 社團活動特徵 | `ex:activity` | `ex:value/{選項}` URI；預設 1–2 個 | `backend/app/generation/vocabulary.py` 的 `ACTIVITY`；`config.py` 的 `GenerationConfig.attributes` |

六類多值屬性可設定 0 個取值，最大值不得超過候選數；每個物件以無放回抽樣選值（`backend/app/generation/config.py` 的 `_check_range`、`validate_config`；`generator.py` 的 `generate_rdf`）。難度／社團類型使用 `ex:{值}`，與其他六類的 `ex:value/{值}` 路徑不同。

Ticket01 核對：六欄容量依序為人物興趣 6、人物專長 5、課程領域 6、課程教學型態 3、社團主題 6、社團活動特徵 4；人物興趣預設 1–3，其餘五欄預設 1–2。各欄獨立接受 `0 ≤ 最小值 ≤ 最大值 ≤ 候選容量`，包含個別或全部 0–0，不新增跨欄位總數限制。前端輸入限制與提交前提示見 `frontend/src/components/GenerationForm.vue`；後端沿用 `backend/app/generation/config.py` 的 `validate_config`、`_check_range`。候選值、URI、固定單值屬性與表格來源均未因本票改動。

| 設定欄位 | 固定候選值 | 程式來源 |
| --- | --- | --- |
| `person_interests` | 人工智慧、資料科學、網路安全、音樂、攝影、運動 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["person_interests"]` |
| `person_expertise` | 人工智慧、資料科學、網路安全、程式設計、數學 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["person_expertise"]` |
| `course_fields` | 人工智慧、資料科學、網路安全、程式設計、數學、音樂 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["course_fields"]` |
| `course_methods` | 講授、實作、討論 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["course_methods"]` |
| `community_themes` | 人工智慧、資料科學、網路安全、音樂、攝影、運動 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["community_themes"]` |
| `community_activities` | 研究、工作坊、讀書會、交流活動 | `backend/app/generation/vocabulary.py` 的 `OPTIONS["community_activities"]` |

## 三種關係方向

| 領域用語／表格鍵 | Property URI | RDF 方向 | 表格列 → 欄 | 程式來源 |
| --- | --- | --- | --- | --- |
| 選課關係／`enrollment` | `ex:enrolledIn` | 有學生身分的人物 → 課程 | 全部人物 → 全部課程 | `backend/app/generation/generator.py` 的 `generate_rdf`；`backend/app/formal_contexts/tables.py` 的 `convert_dataset` |
| 授課關係／`teaching` | `ex:teachesCourse` | 有教師身分的人物 → 課程 | 全部人物 → 全部課程 | `backend/app/generation/generator.py` 的 `generate_rdf`；`backend/app/formal_contexts/tables.py` 的 `convert_dataset` |
| 社團成員關係／`membership` | `foaf:member` | 社團 → 人物，不限學生／教師身分 | 全部人物 → 全部社團，讀取時轉向 | `backend/app/generation/generator.py` 的 `generate_rdf`；`backend/app/formal_contexts/tables.py` 的 `convert_dataset`、`_relation(reverse=True)` |

端點種類與選課／授課的必要身分由 `backend/app/validation/checks.py` 的 `RELATIONS`、`validate` 檢查；目前沒有在 RDF 額外保存人物 → 社團的反向 Property。關係圖的 `backend/app/http/projections.py` 之 `dataset_graph` 同樣將 `foaf:member` 轉為人物 → 社團顯示。

## 六張表映射

| 表格鍵 | 種類 | 列／欄內容 | 程式來源 |
| --- | --- | --- | --- |
| `people` | 形式脈絡 | `foaf:Person` × 身分、興趣、專長，共 13 個固定候選欄 | `backend/app/formal_contexts/tables.py` 的 `_context`、`convert_dataset` |
| `courses` | 形式脈絡 | `aiiso:Course` × 領域、難度、教學型態，共 12 個固定候選欄 | `backend/app/formal_contexts/tables.py` 的 `_context`、`convert_dataset` |
| `communities` | 形式脈絡 | `foaf:Group` × 類型、主題、活動特徵，共 12 個固定候選欄 | `backend/app/formal_contexts/tables.py` 的 `_context`、`convert_dataset` |
| `enrollment` | 關係脈絡表 | 人物 × 課程；以 `ex:enrolledIn` 判斷 | `backend/app/formal_contexts/tables.py` 的 `_relation`、`convert_dataset` |
| `teaching` | 關係脈絡表 | 人物 × 課程；以 `ex:teachesCourse` 判斷 | `backend/app/formal_contexts/tables.py` 的 `_relation`、`convert_dataset` |
| `membership` | 關係脈絡表 | 人物 × 社團；反向查找 `foaf:member` | `backend/app/formal_contexts/tables.py` 的 `_relation`、`convert_dataset` |

表格依 URI 排序並保留 URI 與顯示標籤；名稱不成為身分或 Formal Context 屬性欄。各格依三元組有無填 1／0，未出現的候選屬性仍保留欄位（`backend/app/formal_contexts/tables.py` 的 `_entities`、`_identities`、`_attribute_table`、`_relation`）。`backend/app/http/projections.py` 的 `dataset_entities` 與 `dataset_graph` 均讀取同一保存圖的 `foaf:name` 作為顯示名稱。

## 現行命名更新（2026-12-14）

產生器 `1.6.0` 改以完整片語組合較符合臺灣慣用說法的課程、社團及研究團隊名稱。
規則為 `composed-names-v2`，課程資源為 `synthetic-course-names-v2`，社團資源為 `synthetic-community-names-v3`。
完整片語不足時以「與」串接，排除相鄰片語重複；不再堆疊單獨修飾詞。
修改前後全部詞庫、例子與規模限制見 [命名詞庫](../../docs/generator-naming.md)。
以下 Ticket02／03 保留導入時的歷史紀錄；新版仍保留屬性及關係抽樣結果，舊 RDF 不重新命名。

## Ticket02：課程命名資源與生成檢查（歷史紀錄）

- Ticket02 於產生器 `1.2.0` 導入課程命名；現行 `1.3.1` 仍在完成既有屬性及關係抽樣後才命名課程（`backend/app/generation/generator.py` 的 `generate_rdf`）；不消耗原有亂數，不改領域、難度、人物姓名或關係策略。
- 合成課程清單 `synthetic-course-names-v1` 含六個既有領域與零領域中性名稱；使用不可變規則與清單，不代表真實學校課程或外部語意查證（`backend/app/generation/course_names.py`）。
- 共用規則 `composed-names-v1` 依固定順序使用清單，再組合「領域／中性詞幹：修飾語＋焦點＋課程形式」；碰撞時跳過，組合不足時增加修飾語長度，不用流水號，也沒有清單長度或 300 門上限（`backend/app/generation/naming.py`）。
- 每份新資料集 metadata 的 `naming_resources.courses` 保存清單版本、規則版本與清單／模板內容 SHA-256，連同原有完整設定、seed 與產生器版本追溯（`backend/app/datasets/store.py` 的 `DatasetStore.create`、`backend/app/generation/course_names.py` 的 `naming_resources`）。Ticket03 將雜湊計算抽至 `naming.py` 的 `resource_metadata`，課程清單、模板、規則版本與資源雜湊維持不變。
- `backend/app/generation/name_checks.py` 的 `validate_generated_names` 在新生成階段保留課程名稱單值、唯一及對應已生成領域／零領域中性規則檢查；Ticket03 經同一 `validate_names` 擴充社團檢查。

## Ticket03：社團命名與共同生成（歷史紀錄）

- 產生器版本為 `1.3.1`（`backend/app/generation/generator.py` 的 `GENERATOR_VERSION`）。`generate_rdf` 完成原屬性與三種關係抽樣後依次呼叫 `assign_course_names`、`assign_community_names`，不使用原抽樣亂數，不改人物姓名、學生／教師身分、屬性取值、固定單值或關係分配策略，也不強制兩種社團類型均須出現。
- `backend/app/generation/community_names.py` 的 `COMMUNITY_RULES` 先按已記錄的 `COMMUNITY_TYPE` 分為研究團隊與興趣社團，各自包含人工智慧、資料科學、網路安全、音樂、攝影、運動六個既有主題清單。`rules_for_community` 先核對恰一個支援的類型 URI，再依已記錄的 `THEME` URI 排序選規則；零主題改用同類型的 `NEUTRAL_RULES`，兩類皆使用「探索交流」中性詞幹。不增加、刪除或重抽類型與主題。
- 社團清單版本為 `synthetic-community-names-v2`（`community_names.py` 的 `RESOURCE_VERSION`），清單與模板使用 tuple、不可變 `NamingRule` 及 `MappingProxyType`。研究團隊名稱使用「研究團隊」「研究小組」「研究協作團隊」「研究專題組」等研究語意，興趣社團使用「社」「會」「社群」等興趣語意；零主題名稱同樣反映已記錄類型，不暗示特定主題。共用 `composed-names-v1`（`backend/app/generation/naming.py` 的 `RULE_VERSION`）先使用初始清單，再組合「主題／中性詞幹：修飾語＋焦點＋對應類型的形式」；`UniqueNames.allocate` 跳過碰撞，`NamingRule.candidates` 在組合不足時增加修飾語長度，不用流水號，沒有 100 個社團或初始清單長度上限。
- `assign_course_names` 與 `assign_community_names` 每次各自建立 `UniqueNames`，同一資料集內各自保證課程／社團名稱唯一；不同資料集可重用名稱，不新增人物姓名或跨物件類型的唯一限制。
- `DatasetStore.create` 每次保存獨立資料集、完整設定、seed、產生器版本，以及 `naming_resources.courses`、`naming_resources.communities`。兩類 `naming_resources` 均呼叫 `naming.py` 的 `resource_metadata`，以固定 JSON 編碼計算清單／模板 SHA-256；社團指紋涵蓋兩種已記錄類型的全部主題清單與各自中性規則，課程資源與既有指紋不變。保存的 `catalog_version`、`rule_version`、`sha256` 用於辨識命名條件；同版本與完整設定、seed 比較 RDF 三元組語意，不承諾 Turtle 文字排序或跨版本輸出相同。
- `name_checks.py` 的 `validate_generated_names` 分別以 `AIISO.Course`、`COMMUNITY` 呼叫共用 `validate_names`，並傳入依物件 URI 取得規則的回呼。課程回呼讀取 `FIELD` 後使用 `rules_for_fields`；社團回呼使用 `rules_for_community`，以同一組生成規則同時核對名稱的類型語意與已記錄主題。各次檢查各自維護已用名稱，要求恰一個 Literal、同類唯一，並經 `NamingRule.accepts` 核對至少一個已記錄領域／主題；零取值只接受對應的中性名稱。此檢查只在新生成流程使用。
- 舊資料仍由 `backend/app/datasets/store.py` 的 `DatasetStore.load` 解析保存 RDF，`backend/app/validation/history.py` 的 `run` 沿用通用 `checks.validate`、`tables.validate_tables`，不重新命名或套用新版命名檢查。既有 `1.3.0` 名稱即使未反映社團類型仍原樣讀取；課程／社團流水名、同名不同 URI、原屬性與關係、六表、驗證歷史及既有概念格結果均維持保存語意。名稱仍只供顯示，URI 仍為身分。

## Schema 盤點時點的缺口（2026-11-26）

以下為盤點時點的狀態；現行 `schema.ttl`、正式推理 `standard-rdfs-v1.ttl` 與獨立驗收 Schema 的後續成果見本文件末節及專案檔案。

- 已有 Python 詞彙常數、固定候選值及六張表映射；這些是應用程式規則，並非獨立 RDF Schema 宣告檔（`backend/app/generation/vocabulary.py` 的各常數、`OPTIONS`；`backend/app/formal_contexts/tables.py` 的 `attribute_values`、`convert_dataset`）。
- 現行生成流程綁定前綴並寫入實例三元組，未寫入 `rdfs:Class`、`rdf:Property`、`rdfs:domain`、`rdfs:range`、`rdfs:subClassOf` 或 `rdfs:subPropertyOf` 宣告（`backend/app/generation/generator.py` 的 `generate_rdf`）。
- `ex:Student`／`ex:Teacher` 目前沒有由此流程宣告為 `foaf:Person` 的子類別；屬性候選值 URI 亦未另加型別／標籤三元組（`backend/app/generation/generator.py` 的 `generate_rdf`）。
- 載入流程解析保存的 Turtle，未載入外部本體或執行 RDFS／OWL 推論；驗證是 Python 明列的種類、屬性允許值及關係身分規則（`backend/app/datasets/store.py` 的 `DatasetStore.load`；`backend/app/validation/checks.py` 的 `KINDS`、`ATTRIBUTES`、`RELATIONS`、`validate`）。
- 難度與社團類型「恰一個」是生成行為；通用資料驗證檢查值域，沒有檢查其基數，也不套用新版課程／社團名稱唯一性、類型語意、對應或中性檢查（`backend/app/validation/checks.py` 的 `validate`）。新生成的兩類命名另由 `backend/app/generation/name_checks.py` 的 `validate_generated_names` 負責；其中社團規則取得會檢查恰一個支援類型，不代表正式 Schema 已宣告這些限制。
- 此盤點未查證 FOAF／AIISO 官方定義，亦未把附檔候選 R1–R4、權重、頻率當成現有 Schema。

## 獨立 RDFS 驗收 Schema（Section 1 v0.5）

- 現行 `backend/app/ontology/schema.ttl` 將 `ex:enrolledIn` 與 `ex:teachesCourse` 的 domain 都設為 `foaf:Person`；這是目前程式 Schema 的事實。
- 驗收 fixture `backend/tests/fixtures/rdfs-v05/schema-v0.5.ttl` 使用不同且固定的 domain：修課為 `ex:Student`、授課為 `ex:Teacher`；兩種身分皆為 `foaf:Person` 子類別，兩種關係的 range 均為 `aiiso:Course`。此檔只供 Section 1 v0.5 獨立驗收，不會取代正式 Schema。
- Fixture 的候選階層已對齊正式推理 Schema：`sharedCourseWith → sharedParticipationWith → personRelation`、`sharedCommunityWith → sharedParticipationWith → personRelation`、`rel:friendOf → socialRelationshipWith → personRelation`、`bloodRelatedTo → biologicalKinshipWith → personRelation`；生物學手足與親子分別是 `bloodRelatedTo` 的子屬性。Fixture 與正式 Schema 的差異只在 `rdfs:domain`：fixture 將修課限定為 `ex:Student`、授課限定為 `ex:Teacher`。
- 保留既有詞彙、方向及六張表：`enrolledIn` 為學生 → 課程，`teaching` 為教師 → 課程，RDF 的 `foaf:member` 為社團 → 人物且 membership 表反向讀取；三張形式脈絡分別為 people、courses、communities，三張關係脈絡分別為 enrollment、teaching、membership。
- 這份盤點與 fixture 都不下載或推定外部 FOAF／AIISO 本體內容；外部定義仍未驗證。
