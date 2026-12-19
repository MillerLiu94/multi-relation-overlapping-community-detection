# 01: 建立版面 token 與共用 class，遷移階段權重篩選表單

**What to build:** 建立 spacing、radius 與版面 token，以及 stack、cluster、auto-grid、filters、field、with-sidebar、kv-list、gap 間距等共用版面 class；接入全域樣式並補上使用說明。將階段權重比較的篩選欄位與人物配對篩選列改用新 class，其餘外觀與操作維持不變。

**Blocked by:** None (can start immediately)

**Status:** completed

- [x] 新 token 與共用 class 已定義、由全域樣式載入，間距與圓角數值符合規格。
- [x] 使用說明文件列有 token、共用 class、斷點語意與組裝範例。
- [x] 階段權重比較的欄位與人物配對篩選列使用 `.field`、`.filters` 等共用 class，重複的 scoped 版面規則已移除。
- [x] 桌面與手機寬度下篩選列可自動換行、無橫向溢出，其餘視覺與操作不變。
- [x] 建置成功，階段權重與正式權重實驗相關自動化測試通過，新增與修改檔案不超過 200 行。
