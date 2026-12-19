# 前端版面系統規格

Status: completed

更新日期：2026-12-16。

## Problem Statement

前端版面樣式分散在 33 個 Vue 元件的 scoped style 與 12 個 CSS 檔中，重複出現垂直堆疊、篩選列、表單欄位、標籤值列、自動欄位與主內容加側欄等寫法。間距混用 px 與 rem（30 多種 `gap` 寫法），響應式斷點有 10 種零散數值（420–1200px），每次新增區塊都要重新拼一次版面規則。

## 目標與範圍

建立一組不新增依賴的原生 CSS token 與共用版面 class，並遷移重複最明顯的區塊；其餘元件之後碰到再改。

- 做：`tokens.css`、`layout.css`、`main.js` 引入順序、指定遷移清單、`docs/ui-layout.md` 使用說明。
- 不做：12 欄格線、Vue 版面包裝元件、新 npm 套件、玻璃材質與 Element Plus 主題調整、全站一次性遷移、三欄 `workbench-body` 與未遷移元件的斷點。
- 視覺容許小幅統一：遷移處間距可能差 1–2px，但外觀結構與響應式行為不變。

## Token

新增 `frontend/src/styles/tokens.css`，沿用既有 `--text-*`、顏色與玻璃 token，不重新定義它們。

- 間距：`--space-1: 4px`、`--space-2: 8px`、`--space-3: 12px`、`--space-4: 16px`、`--space-5: 24px`、`--space-6: 32px`、`--space-7: 48px`、`--space-8: 64px`。
- 圓角：`--radius-xs: 4px`、`--radius-sm: 8px`、`--radius-md: 12px`、`--radius-lg: 16px`、`--radius-xl: 24px`、`--radius-pill: 999px`。只用於新共用 class 與遷移區塊；既有 `--glass-radius`、`--lg-radius` 不變。
- 版面：`--content-max: 1520px`、`--page-gutter: clamp(16px, 3vw, 48px)`、`--rail-width: 76px`、`--sidebar-min: 260px`、`--sidebar-max: 360px`、`--sidebar-width: 320px`、`--kv-label-width: 72px`。
- 斷點（語意常數）：620px（手機）、760px（平板）、920px（側欄收合）、1100px（緊湊桌面）。原生 CSS 的 `var()` 不能放進 `@media`，因此這些值寫在 `tokens.css` 註解，由共用 CSS 直接使用；目前共用 class 實際用到 620 與 920。

## 共用 class

新增 `frontend/src/styles/layout.css`，單檔不超過 200 行；在 `main.js` 的 `style.css` 之後、玻璃樣式之前引入。class 只控制版面，不處理顏色、玻璃或元件主題。

| class | 行為 |
| --- | --- |
| `.stack` | 垂直 grid，預設 `gap: var(--space-3)`、`min-width: 0`；可疊 `.gap-1`～`.gap-8` 覆寫 gap |
| `.cluster` | 可換行水平群組，`align-items: center`、預設 gap 8px；`.cluster-between` 加 `justify-content: space-between` |
| `.auto-grid` | 自適應等寬欄位：`repeat(auto-fit, minmax(min(100%, 16rem), 1fr))`、gap 12px、子項 `min-width: 0`；`.auto-grid-compact` 最小 12rem、`.auto-grid-wide` 最小 24rem |
| `.filters` | 篩選列：`repeat(auto-fit, minmax(min(100%, 16rem), 1fr))`、列距 8px／行距 12px、`align-items: end` |
| `.field`、`.field-head`、`.field-label`、`.field-hint` | 表單欄位：標籤與控制項垂直堆疊（gap 4px、`min-width: 0`）；`.field-head` 可換行對齊基準線；標籤與提示沿用 muted 與 `--text-xs`；`.field` 內的 `.el-select`、`.el-input`、`.el-input-number` 寬度 100% |
| `.with-sidebar` | 主內容加側欄：`minmax(260px, 360px) minmax(0, 1fr)`、gap 24px、頂部對齊；≤920px 收成單欄、gap 16px |
| `.kv-list` | 標籤值列：直接子 `div` 為 `var(--kv-label-width, 72px) minmax(0, 1fr)`、gap 8px；≤620px 改上下堆疊、gap 4px |

## 遷移清單

第一批集中在重複樣式最多的 weight／inference、relationship、validation 與 entity 區塊。

- **篩選列與表單欄位**：`StageWeightComparisonFilters.vue`、`StageWeightPairs.vue`、`InferenceStageWeights.vue`、`RelationshipWeights.vue`、`AnalysisRelationshipList.vue`、`PersonRelationships.vue`、`InferenceFactsTable.vue`、`ValidationPanel.vue`＋`components/validation-panel.css`。改用 `.field`、`.field-label`、`.field-hint`、`.filters`，刪掉對應的重複規則。
- **垂直堆疊與自動欄位**：`StageWeightPair.vue`、`StageWeightSummary.vue`、`InferenceStageWeightComparison.vue`、`RelationshipAnalysis.vue`，以及上述 weight／inference 元件。改用 `.stack` 加 `.gap-*`；`InferenceStageWeightComparison.vue` 的 `.stage-results` 改用 `.auto-grid.auto-grid-wide`。
- **主內容加側欄與標籤值清單**：`EntityBrowser.vue` 的 `.entity-browser` 改用 `.with-sidebar`；`ValidationPanel.vue` 的問題明細與 `DatasetInspector.vue` 的摘要屬性改用 `.kv-list`。`DatasetInspector.vue` 只在 template 加 class，`components/workbench.css` 只刪掉被取代的 grid 規則。
- 保留各元件自己的視覺樣式（背景、邊框、padding、字級微調、特殊欄寬）；不遷移 `workbench-body`、Lattice 系列、DatasetBrowser、GenerationForm、HistoryPanel 等其餘元件。

## 使用說明

新增 `docs/ui-layout.md`，列出 token、共用 class、斷點語意與組裝範例。

## 驗證

- 在 `frontend` 執行 `npm run build`。
- 執行受影響的 Playwright 測試：`stage-weights`、`formal-weight-experiments`、`relationship-analysis`、`person-relationships`、`workflow`。
- 以瀏覽器截圖比對遷移區塊在 1440px 與 390px 寬的改前／改後：沒有橫向溢出、篩選列可自動換行、`.with-sidebar` 在 ≤920px 收合、`.kv-list` 在 ≤620px 上下堆疊。
- 確認新增與修改的檔案不超過 200 行。

## 工作區限制

目前工作區已有未提交修改；只改遷移相關行，不覆蓋其他變更，也不自行 commit。
