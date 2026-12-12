# 五人重疊社群案例

沿用既有的 `aecommunity.ttl` 與 `aecommunity.json` 作為下游模組驗收資料。將兩個同名檔案放在同一個資料集目錄，再透過 `DatasetStore` 載入：

```python
from app.datasets.store import DatasetStore

store = DatasetStore(dataset_dir)
graph, metadata = store.load("aecommunity")
```

`aecommunity.json` 是這份手寫案例的資料集 metadata，記錄 ID、建立時間及好友／血緣資料的涵蓋狀態；它沒有產生器設定或 seed，因此這份案例應以 `load` 一起讀取 RDF 與 metadata，不使用 `load_config`。

案例人物沿用以下 URI：

| 人物 | URI |
| --- | --- |
| A | `https://example.org/ae-community/A` |
| B | `https://example.org/ae-community/B` |
| C | `https://example.org/ae-community/C` |
| D | `https://example.org/ae-community/D` |
| E | `https://example.org/ae-community/E` |

固定參考結果見 [`aecommunity.expected.json`](./aecommunity.expected.json)：人物社群為 A／B／C 與 C／D／E，唯一重疊成員為 C。同檔另記錄權重版本（R1 1、R2 2、R3 3、R4 5）、距離規則及六組有直接關係人物的權重合計與距離；`test_aecommunity_fixture.py` 會由原始 RDF 重算關係類型並核對這張表。距離與分群計算仍由下游模組依既有測試驗收。
