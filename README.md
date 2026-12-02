# 大學知識結構研究工具

研究用 RDF 合成資料產生器。可設定學生、教師、課程與社團資料，保存可重現的資料集，並瀏覽實體、六張二元表與互動關係圖。

## 環境需求

- Python 3.10 或更新版本
- Node.js 20.19+ 或 22.12+，以及 npm

## 快速啟動

需要開啟兩個終端機，分別啟動後端與前端。

### 1. 啟動後端

在專案根目錄開啟終端機。

Windows PowerShell：

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

macOS 或 Linux：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

後端 API 文件會在 [http://localhost:8000/docs](http://localhost:8000/docs) 開啟。

### 2. 啟動前端

在另一個終端機，從專案根目錄執行：

```bash
cd frontend
npm ci
npm run dev
```

開啟 [http://localhost:5173](http://localhost:5173)。前端預設會連接 `http://localhost:8000/api`。

生成的資料集預設保存在專案根目錄的 `data/datasets/`。若需改用其他位置，可在啟動後端前設定 `DATASET_DIR` 環境變數。

## 常用指令

在 `frontend/` 目錄執行：

```bash
npm run build                 # 建置前端
npx playwright install chromium  # 首次執行瀏覽器測試前安裝 Chromium
npm run test:e2e              # 執行瀏覽器端到端流程
npm run benchmark:presentation  # 計時 2,300 節點關係圖呈現
```

Playwright 測試會自動啟動前後端，並使用暫存資料目錄。`DATASET_DIR` 和 `VITE_API_URL` 可分別設定後端資料保存位置與前端 API URL；前端 URL 應包含 `/api`，例如 `http://localhost:8000/api`。
