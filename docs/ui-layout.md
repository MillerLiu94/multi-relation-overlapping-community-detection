# 前端版面系統

版面 token 與共用 class 由 `frontend/src/main.js` 在 `style.css` 之後、玻璃樣式之前載入：

```js
import './style.css'
import './styles/tokens.css'
import './styles/layout.css'
import './glass.css'
```

`styles/layout.css` 只負責排列與間距，不處理顏色、玻璃、外框或元件主題。既有 `--text-*`、顏色與玻璃 token 維持原定義。

## Token

定義於 `frontend/src/styles/tokens.css` 的 `:root`。

- 間距：`--space-1` 4px、`--space-2` 8px、`--space-3` 12px、`--space-4` 16px、`--space-5` 24px、`--space-6` 32px、`--space-7` 48px、`--space-8` 64px。
- 圓角：`--radius-xs` 4px、`--radius-sm` 8px、`--radius-md` 12px、`--radius-lg` 16px、`--radius-xl` 24px、`--radius-pill` 999px。僅用於新共用 class 與已遷移區塊；既有 `--glass-radius`、`--lg-radius` 不變。
- 版面：`--content-max` 1520px、`--page-gutter` `clamp(16px, 3vw, 48px)`、`--rail-width` 76px、`--sidebar-min` 260px、`--sidebar-max` 360px、`--sidebar-width` 320px、`--kv-label-width` 72px。

### 斷點語意

原生 CSS 的 `var()` 不能放入 `@media`，因此斷點以固定數值寫在共用 CSS，語意常數記於 `tokens.css`：

| 名稱 | 寬度 | 用途 |
| --- | --- | --- |
| 手機 | 620px | 標籤值列改上下堆疊、手機版元件調整 |
| 平板 | 760px | 平板版面調整 |
| 側欄收合 | 920px | `.with-sidebar` 收成單欄 |
| 緊湊桌面 | 1100px | 緊湊桌面版調整 |

目前 `layout.css` 的共用 class 實際使用 620px 與 920px。`filters`、`auto-grid` 以容器寬度自動換行，不需要固定斷點。

## 共用 class

- `.stack`：垂直單欄 grid（`minmax(0, 1fr)`），預設 `gap: var(--space-3)`、`min-width: 0`，子項也設為 `min-width: 0`。加上 `.gap-1`～`.gap-8` 可覆寫間距。
- `.cluster`：可換行水平群組，垂直置中、預設 gap 8px；`.cluster-between` 加上左右撐開。
- `.auto-grid`：自適應等寬欄位，最小 16rem、gap 12px，子項 `min-width: 0`；`.auto-grid-compact` 最小 12rem，`.auto-grid-wide` 最小 24rem。
- `.filters`：篩選列，自適應等寬欄位最小 16rem、row-gap 8px、column-gap 12px、`align-items: end`。
- `.field`、`.field-head`、`.field-label`、`.field-hint`：表單欄位。`.field` 垂直堆疊標籤與控制項（gap 4px、`min-width: 0`），內部 `.el-select`、`.el-input`、`.el-input-number` 寬度 100%；`.field-head` 可換行並依基準線對齊；標籤與提示使用 muted 色與 `--text-xs`。
- `.with-sidebar`：主內容加側欄的雙欄版面，欄寬 `minmax(260px, 360px) minmax(0, 1fr)`、gap 24px、頂部對齊；≤920px 收成單欄、gap 16px。
- `.kv-list`：標籤值列，直接子 `div` 採 `var(--kv-label-width, 72px) minmax(0, 1fr)`、gap 8px；≤620px 改為上下堆疊、gap 4px。

## 組裝範例

### 篩選表單

```html
<div class="filters">
  <label class="field">
    <span class="field-label">搜尋人物</span>
    <el-input v-model="query" clearable />
  </label>
  <label class="field">
    <span class="field-label">關係類型</span>
    <el-select v-model="type" clearable />
  </label>
</div>
```

### 垂直堆疊與自動欄位

```html
<div class="stack gap-4">
  <section class="stack gap-2">…</section>
  <div class="auto-grid auto-grid-wide">
    <article>…</article>
    <article>…</article>
  </div>
</div>
```

### 側欄與標籤值列

```html
<div class="with-sidebar">
  <div class="entity-list">…</div>
  <section>
    <dl class="kv-list">
      <div><dt>實體總數</dt><dd>120</dd></div>
      <div><dt>生成器</dt><dd>1.6.0</dd></div>
    </dl>
  </section>
</div>
```

需要特殊欄寬時可在容器設定 `--kv-label-width`；卡片背景、邊框、內距與字級仍由各元件自己的樣式負責。未遷移的區塊維持原樣，之後修改時再逐步套用。
