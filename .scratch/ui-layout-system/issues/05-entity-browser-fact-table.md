# 05: 遷移實體瀏覽側欄與事實表篩選

**What to build:** 實體瀏覽的左右版面改用 `.with-sidebar`（920px 收合），事實表的工具列、篩選列與篩選欄位改用 `.stack`、`.filters`、`.field`，移除原本會與全域 class 衝突的 scoped 篩選樣式。

**Blocked by:** 01 (建立版面 token 與共用 class，遷移階段權重篩選表單)

**Status:** completed

- [x] 實體瀏覽使用 `.with-sidebar`，≤920px 收成單欄，原本的 scoped grid 與媒體查詢已移除。
- [x] 事實表篩選使用 `.filters`、`.field`、`.stack`，不再有 scoped `.filters`，工具列與篩選欄可自動換行。
- [x] 建置成功，相關自動化測試與桌面／手機截圖檢查通過，修改檔案不超過 200 行。
