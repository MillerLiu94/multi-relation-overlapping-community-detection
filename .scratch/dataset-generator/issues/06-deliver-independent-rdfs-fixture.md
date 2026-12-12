# 06: 交付獨立 RDFS 案例與固定驗收 Schema

**What to build:** 研究者可取用 Section 1 v0.5 第 6.4 節的原始 RDF、固定驗收用 Schema 與 T01–T10 對照，分別核對原始資料檢查和推理結果。案例可直接使用固定資料驗收。

**Blocked by:** None (can start immediately).

**Status:** completed

- [x] 提供可直接載入的原始 Turtle。A、B 修讀 Course1、同為 Group1 成員，A 有一筆指向 B 的生物學手足紀錄，T 教授 Course1。僅明列 B 的學生型別及 Group1 的社團型別，保留 A 的學生型別、T 的教師型別、A／B／T 的人物型別與 Course1 的課程型別缺口。
- [x] 提供獨立且可識別版本的驗收用 Schema。依第 6.4 節固定學生與教師子類別、選課與授課的定義域和值域，以及候選關係階層。同步核對詞彙盤點，記錄現行 Schema 的兩個角色定義域均為 foaf:Person、驗收用 Schema 分別使用學生與教師，並列明既有詞彙、RDF 方向及六張脈絡表對應。未查核的 FOAF／AIISO 外部定義維持未驗證。
- [x] 分別執行及保存原始資料檢查和標準 RDFS 驗收的結果。原始檢查須指出 A 的選課紀錄缺少學生型別（T10）。標準 RDFS 須推得 A 為學生、T 為教師、A／B／T 為人物、Course1 為課程，以及 A 指向 B 的血緣、親屬和上位人物關係。僅執行標準 RDFS 時，確認共同修課、共同社團、好友和逆向手足關係均未新增（T01–T04）。
- [x] 交付自訂規則及規則後 RDFS 的對照（T05–T06）。A 與 B 形成共同修課與共同社團關係，證據分別回指 Course1 和 Group1，排除授課者 T 與自我配對。後續 RDFS 應得出學習、共同參與與上位人物關係，先前已得出的事實只計入首次新增階段。
- [x] 核對原始 RDF 保持原樣、既有三元組不計入新增、相同條件重跑的 RDF 圖等價，並將完整新增三元組數與必要／禁止事實的檢查分開記錄（T07）。
- [x] 提供距離及脈絡表的下游參考（T08–T09）。A 與 B 的 R1、R2、R4 各計一次，示範無頻率加權距離為 1/8。脈絡表對照使用固定物件及欄位，記錄型別與關係的 0／1 差異，保留原始 RDF 關係方向。
- [x] 正式 Schema 選定、推理流程及結果瀏覽由推理模組負責。正式合成資料仍保留既有型別宣告。
- [x] 每個新增或修改的實作與測試原始碼檔案均不超過 200 行。

## Comments

- 交付物位於 `backend/tests/fixtures/rdfs-v05/`；驗收測試為 `backend/tests/test_rdfs_v05_fixture.py`。完整 OWL-RL RDFS 第一階段新增 453 個三元組，包含通用詞彙公理及 `rdfs:Resource` 型別；再加自訂規則 4 個及第二階段 RDFS 5 個，T07 最終完整差異為 462 個三元組。T10 由既有原始資料驗證器實際執行並保存於 `raw-check-results.json`。
- 詞彙差異已記錄在 `.scratch/dataset-generator/vocabulary-inventory.md`。新增測試原始碼 185 行；固定 reasoner 與 RDFLib 的測試需求見 `backend/requirements-rdfs-fixture.txt`。
- 驗證：`backend` 完整 pytest 套件 255 passed；fixture 測試 4 passed。
- T01–T06 已補進 `expected-results.json`，以 `stage` 標明適用階段並附 `required`／`forbidden` 事實清單；新增 `backend/tests/test_rdfs_v05_stages.py` 重算三個階段並逐項核對，避免契約與已保存的閉包漂移。狀態改為 completed。
