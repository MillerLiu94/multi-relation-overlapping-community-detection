# Sec1 與 Sec2 交付核對

核對日期 2026-11-28。以專案內各節的既有訪談決議及驗收範圍為準。這裡的 Sec1 與 Sec2 指拆分的開發規格，與會議文件 v0.4 的章節編號各自獨立。核對基準為 branch `codex/ontology-semantic-modeling-01-shared-course-relations` 上開始本輪時的工作區，含原有未提交修改。

## Sec1｜資料集與資料產生器

| 已確認範圍 | 核對結果 | 依據 |
| --- | --- | --- |
| DS-01 六類屬性數量 | 前後端可各別設定範圍與 0–0；依欄位候選容量驗證，接受後可保存並重載。 | [生成設定](../../backend/app/generation/config.py)、[API 測試](../../backend/tests/test_attribute_ranges_api.py)、[瀏覽器測試](../../frontend/tests/generation-attribute-ranges.spec.js) |
| DS-01 課程及社團名稱 | 同一資料集內同類名稱不重複；命名配合已記錄的領域、主題與社團類型。涵蓋零屬性、中性名稱、重現性，以及 300 門課／100 個社團。 | [課程重現測試](../../backend/tests/test_course_names_reproducibility.py)、[社團 API 測試](../../backend/tests/test_community_names_api.py)、[社團瀏覽器測試](../../frontend/tests/community-name-types.spec.js) |
| DS-02 既有詞彙盤點 | 已有命名空間、實體、屬性值、三種 RDF 關係方向及六張表對照。正式 Schema 的後續成果見 Sec2。 | [詞彙盤點](../dataset-generator/vocabulary-inventory.md)、[現行 Schema](../../backend/app/ontology/schema.ttl) |
| DS-06 必要驗證、重現與舊資料 | 保存產生器版本、設定、種子、命名資源版本及資料快照。舊資料維持原有名稱、URI 與表格語意。 | [資料集儲存](../../backend/app/datasets/store.py)、[課程及社團舊資料測試](../../backend/tests/test_course_names_legacy_api.py) |

**文件落差。** 主規格仍標為 `needs-info` 且寫著尚未實作，三張實作票已有完成記錄。詞彙盤點中的 Schema 缺口反映 Sec1 的盤點時點，應搭配 Sec2 的現行 Schema 閱讀。原附件的五人研究示範資料、延伸脈絡表與權重等功能分屬後續範圍。 [Sec1 規格](../dataset-generator/spec.md) · [Sec1 訪談紀錄](../dataset-generator/discussion.md)

**後續更新（2026-12-21）。** Section 1 主規格已於 2026-12-03 依 v0.5 訪談更新為現行版本；實作票為 01–04、06，狀態皆為 `completed`。社團命名的類型語意已補入 Section 1 第 2.4 節與開發規格；五人重疊社群案例已依同日範圍調整移出 Section 1，改列下游參考。

## Sec2｜Ontology 語意建模

| 已確認範圍 | 核對結果 | 依據 |
| --- | --- | --- |
| 正式 Schema 與四種關係 | 可讀取現有 Schema 及歷史 Schema。R1、R2 依原始事實推導並列出全部證據。R3 使用 `rel:friendOf`，R4 使用 `ex:bloodRelatedTo`，各自獨立合成。 | [Schema](../../backend/app/ontology/schema.ttl)、[共同修課測試](../../backend/tests/test_shared_course_api.py)、[共同社團測試](../../backend/tests/test_shared_community_api.py)、[好友測試](../../backend/tests/test_friend_api.py)、[血緣測試](../../backend/tests/test_blood_api.py) |
| 親屬階層與既有關係 | 生物學手足、親子可提供血緣推論；親子保留方向，原有六張二元表可使用，`foaf:member` 的 RDF 與表格方向經測試。 | [親屬語意測試](../../backend/tests/test_kinship_semantics.py)、[六張表瀏覽器測試](../../frontend/tests/context-tables.spec.js) |
| 查看、相容與歷史 | 圖可篩選七種關係，列表可完整分頁瀏覽。歷史 RDF 與可執行規則可分別選取，舊資料未生成的類型和已生成的零配對可區分。 | [歷史規則測試](../../backend/tests/test_rule_history.py)、[關係圖測試](../../frontend/tests/relationship-graph.spec.js)、[大型結果測試](../../frontend/tests/large-relationship-results.spec.js) |

**追溯邊界。** 歷史重算會選取指定 RDF 快照及規則版本，生成設定的後設資料來自該資料集紀錄。歷史 RDF 快照沒有各自的生成設定檔。 [歷史資料來源](../../backend/app/relationship_analysis/history.py)

**文件落差。** 主規格仍標為待確認草案。前七張實作票的分流狀態仍為 `ready-for-agent`，驗收項目已勾選。推導後 RDF 匯出在訪談中仍是範圍假設。 [Sec2 規格](../ontology-semantic-modeling/spec.md) · [Sec2 訪談紀錄](../ontology-semantic-modeling/discussion.md)

## 驗證紀錄

- 後端全量 182 項通過。依賴套件與既有 FastAPI 啟動掛鉤共發出 3 項棄用提醒。
- Chromium 15 項重點案例通過。涵蓋生成範圍與零值、社團名稱、六張表、好友與血緣、舊資料、證據、歷史版本、關係圖與大型結果。
- 核對採用暫存資料目錄與獨立瀏覽器測試服務。Sec1、Sec2 的產品缺口與文件狀態在本次以核對紀錄交付。
