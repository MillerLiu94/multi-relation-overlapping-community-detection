# 三類別 RCA 第 1 輪快照與配對判讀

重跑：`python backend/experiments/run_three_context_snapshot.py`

執行識別：`20261218T070206Z-3927578b`；建立時間：`2026-12-18T07:02:06.301589+00:00`；整體驗收：通過。

完整設定見 [settings.json](settings.json)，可機讀結果見 [result.json](result.json)，執行清單見 [manifest.json](manifest.json)。

## 對照規則

- 縮放：三類別都讀取第 0 輪概念格快照，同步縮放並各重算一次概念格。
- 來源別名：同類別符合物件完全相同的關係欄合併；別名以關係類型方向、目標類別與目標外延識別。
- 配對判讀：完整判讀交接與稀疏交接皆須完整涵蓋物件兩端；稀疏交接明定未列配對為 0；反向僅在同版本同範圍直接轉置時沿用涵蓋判定；任一選用方向仍有未知配對時輸出「輸入不完整」並停止候選產生。
- 候選規則：內涵至少含一個關係屬性、extent 達最小群規模且小於全體人物（標記「一輪對照候選」）。

## 三類別案例（稀疏交接）

- 狀態：`complete`（第 1 輪同步縮放與一輪對照候選選取已完成）；資料版本 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`；最小群規模 `3`。
- 輸入：[inputs/threeContextRca.ttl](inputs/threeContextRca.ttl)（sha256 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`）、[inputs/threeContextRca.json](inputs/threeContextRca.json)、[inputs/handoff-sparse.json](inputs/handoff-sparse.json)。
- 初始概念格：人物 `initial-lattices-v1-e678d954f0a607c7:people`（`lattice-v0-80c1a8418fe0a25e`）；課程 `initial-lattices-v1-e678d954f0a607c7:courses`（`lattice-v0-2fa1cbf04d74ae44`）；社團 `initial-lattices-v1-e678d954f0a607c7:communities`（`lattice-v0-41e99d89c9472ba3`）。
- 選用方向：`enrollment:forward`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／正向（人物→課程），反向沿用正向涵蓋：否）；`enrollment:reverse`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／反向（課程→人物），反向沿用正向涵蓋：是）；`membership:forward`（版本 `pairs-v1-05e972a7da44d3d2`，社團成員關係／正向（人物→社團），反向沿用正向涵蓋：否）；`membership:reverse`（版本 `pairs-v1-05e972a7da44d3d2`，社團成員關係／反向（社團→人物），反向沿用正向涵蓋：是）。
- 推理來源：fixed_rdf_snapshot。

### 第 1 輪快照重點

- 由社團 X 得到人物概念 P／Q：是。
- 來源別名 `membership:forward:people->communities:4dd2c3e89995`：目標概念 `1`（外延 X），讀取第 0 輪，格版本 `lattice-v0-41e99d89c9472ba3`，支持配對 P：P–X；Q：Q–X。
- 人物：第 1 輪概念 4 個，原有欄 13 欄、關係欄 3 欄分開保留。
- 課程：第 1 輪概念 3 個，原有欄 12 欄、關係欄 3 欄分開保留。
- 社團：第 1 輪概念 4 個，原有欄 12 欄、關係欄 3 欄分開保留。
- 合併欄位 `relation:e60bc3aadc6ec0d8` 保留 2 個來源別名：enrollment:forward、membership:forward。
- 第 1 輪候選：空（一輪對照候選 0 個）；排除診斷：（空）（未達最小群規模）；S（未達最小群規模）；P／Q（未達最小群規模）；P／Q／R／S／T（涵蓋全體人物）。

## 三類別案例（完整判讀交接）

- 與稀疏交接第 1 輪結果相同：是。

## 三類別案例（輸入不完整診斷）

- 狀態：`input_incomplete`（輸入不完整）；資料版本 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`；最小群規模 `3`。
- 輸入：[inputs/threeContextRca.ttl](inputs/threeContextRca.ttl)（sha256 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`）、[inputs/threeContextRca.json](inputs/threeContextRca.json)、[inputs/handoff-incomplete.json](inputs/handoff-incomplete.json)。
- 初始概念格：人物 `initial-lattices-v1-e678d954f0a607c7:people`（`lattice-v0-80c1a8418fe0a25e`）；課程 `initial-lattices-v1-e678d954f0a607c7:courses`（`lattice-v0-2fa1cbf04d74ae44`）；社團 `initial-lattices-v1-e678d954f0a607c7:communities`（`lattice-v0-41e99d89c9472ba3`）。
- 選用方向：`enrollment:forward`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／正向（人物→課程），反向沿用正向涵蓋：否）；`enrollment:reverse`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／反向（課程→人物），反向沿用正向涵蓋：是）；`membership:forward`（版本 `pairs-v1-05e972a7da44d3d2`，社團成員關係／正向（人物→社團），反向沿用正向涵蓋：否）；`membership:reverse`（版本 `pairs-v1-1ff90aa6530e53c3`，社團成員關係／反向（社團→人物），反向沿用正向涵蓋：否）。
- 推理來源：fixed_rdf_snapshot。

### 輸入不完整診斷

- 原因：輸入不完整，停止候選產生：membership:reverse 反向與正向版本不同，須有自己的涵蓋判讀；涵蓋狀態未知；未列配對維持未知。
- 第 1 輪結果：未執行縮放（`round1` 為空），候選產生已停止。
- `membership:reverse`：反向與正向版本不同，須有自己的涵蓋判讀；涵蓋狀態未知；未列配對維持未知。（未知配對 14 筆，涵蓋 `unknown`，缺席語意 `unknown`）。

## 三類別案例（關閉社團成員兩方向）

- 狀態：`complete`（第 1 輪同步縮放與一輪對照候選選取已完成）；資料版本 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`；最小群規模 `3`。
- 輸入：[inputs/threeContextRca.ttl](inputs/threeContextRca.ttl)（sha256 `607470f3ac7777db895b48ebb49500488ab76165dc511325a3ee8796ed9acc6c`）、[inputs/threeContextRca.json](inputs/threeContextRca.json)、[inputs/handoff-sparse.json](inputs/handoff-sparse.json)。
- 初始概念格：人物 `initial-lattices-v1-e678d954f0a607c7:people`（`lattice-v0-80c1a8418fe0a25e`）；課程 `initial-lattices-v1-e678d954f0a607c7:courses`（`lattice-v0-2fa1cbf04d74ae44`）；社團 `initial-lattices-v1-e678d954f0a607c7:communities`（`lattice-v0-41e99d89c9472ba3`）。
- 選用方向：`enrollment:forward`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／正向（人物→課程），反向沿用正向涵蓋：否）；`enrollment:reverse`（版本 `pairs-v1-e3b29262b4722fab`，選課關係／反向（課程→人物），反向沿用正向涵蓋：是）。
- 推理來源：fixed_rdf_snapshot。

### 關閉社團成員關係兩方向

- 關係欄來源類型：enrollment。
- 人物第 1 輪概念外延：（空）；S；P／Q／R／S／T。
- 第 1 輪候選數：0。
