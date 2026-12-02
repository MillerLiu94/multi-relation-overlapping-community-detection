# 07: 建立基準資料與端到端驗證流程

**What to build:** 研究者能以已知內容的小型資料核對 RDF 與表格轉換結果，並驗證主要研究資料流程及其規模表現。

**Blocked by:** 02: 產生可重現的 RDF 合成資料; 04: 將資料集轉換成六張二元表格; 05: 提供研究資料設定與資料集瀏覽頁面; 06: 提供表格與互動關係圖檢視

**Status:** ready-for-human

- [x] 建立手動設計的小型基準資料，核對已知實體、關係及六張表格內容。
- [ ] 驗證設定、生成、保存、重新載入、表格及互動圖的主要瀏覽器端到端流程。
- [x] 以小型資料檢查正確性，並評估數千物件規模的後端生成與資料轉換效能。
- [ ] 執行瀏覽器端到端流程與數千物件圖表呈現計時。

## Comments

- Added `backend/tests/fixtures/reference.ttl` and known-answer assertions for entity labels, attributes, enrollment, teaching, and membership across all six binary tables.
- Added API workflow coverage for configuration submission, persistence/listing, reloaded detail, table conversion, and graph projection. Run with `PYTHONUTF8=1 python -m pytest backend/tests/test_reference_flow.py -q` (2 passed).
- Benchmark command: `PYTHONPATH=backend python backend/tests/benchmark_dataset.py`. At 2,300 entities (22,797 triples, 7,000 graph edges), generation took 1.616s, six-table conversion 1.452s, entity projection 0.114s, and graph projection 0.191s on the implementation environment. These are observations, not performance thresholds.
- `npm run build` passed. Vite reports a 1,715.85 kB minified JS bundle (502.53 kB gzip); record for future presentation performance work.
- Added Playwright browser workflow and a 2,300-node graph stabilization benchmark. These checks have not yet been run in this environment.
