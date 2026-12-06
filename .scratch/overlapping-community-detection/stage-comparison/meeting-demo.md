# A–E 五人案例：會議展示

## 開啟既有 2D 關係圖

使用本交付保存的原案資料集 `aecommunity`：

```powershell
$env:DATASET_DIR = (Resolve-Path 'data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/records').Path
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

在另一個終端機啟動前端：

```powershell
Set-Location frontend
npm run dev
```

開啟 Vite 顯示的網址，在資料集清單選取 ID 為 `aecommunity`、日期為 2026-11-29 的列，再依序開啟「關係分析」→「互動關係圖」。保留所有關係類別與連線文字，即可從人物和課程、社團的共享端點核對 R1/R2；直接的好友與血緣線則核對 R3/R4。圖表與推理紀錄使用同一份 A–E RDF 快照。

## 人物 URI 對照

| 人物 | URI |
| --- | --- |
| A | `https://example.org/ae-community/A` |
| B | `https://example.org/ae-community/B` |
| C | `https://example.org/ae-community/C` |
| D | `https://example.org/ae-community/D` |
| E | `https://example.org/ae-community/E` |

## 六個直接配對

| 配對 | 關係與圖上可核對的證據 | 距離 |
| --- | --- | ---: |
| A–B | R1：共同修課 `courseAB`；R2：共同社團 `clubAB` | `1/3` |
| A–C | R3：好友 | `1/3` |
| B–C | R2：共同社團 `clubBC` | `1/2` |
| C–D | R1：共同修課 `courseCD`；R2：共同社團 `clubCD` | `1/3` |
| C–E | R3：好友 | `1/3` |
| D–E | R4：血緣 `bloodRelatedTo` | `1/5` |

無頻率加權距離取已成立關係權重總和的倒數：R1=`1`、R2=`2`、R3=`3`、R4=`5`。門檻是 `0.5`，最小社群規模是三人。B–C 的 `1/2` 剛好落在門檻上，因此也保留為連線。A–D、A–E、B–D、B–E 沒有直接關係，距離為 `∞`。

## 對稱距離矩陣

|  | A | B | C | D | E |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A** | 0 | 1/3 | 1/3 | ∞ | ∞ |
| **B** | 1/3 | 0 | 1/2 | ∞ | ∞ |
| **C** | 1/3 | 1/2 | 0 | 1/3 | 1/3 |
| **D** | ∞ | ∞ | 1/3 | 0 | 1/5 |
| **E** | ∞ | ∞ | 1/3 | 1/5 | 0 |

## 社群與重疊

六條保留連線形成兩個至少三人的極大團：`{A,B,C}` 和 `{C,D,E}`。C 同時連到兩側社群，且同時屬於兩個群；A、B 只在第一群，D、E 只在第二群，因此 C 是唯一重疊成員。

本次的逐階段分群、配對證據、S0 初始概念格及 RCA 候選來源保存在[原案對照結果](../../../data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/cases/aecommunity/comparison.json)；相同推理工作的原始輸入與 S0–S2 結果可從[執行清單](../../../data/experiments/overlapping-community-detection/stage-comparison/runs/20261206T120256Z-9c99900f/manifest.json)取回。
