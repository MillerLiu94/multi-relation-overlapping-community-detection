"""封閉概念列舉器：由固定二元脈絡介面逐項產生外延與意涵。"""
ENUMERATOR_VERSION = "close-by-one-v1"


def _masks(people, columns, values):
    if len(values) != len(people) or any(len(row) != len(columns) for row in values):
        raise ValueError("二元矩陣的列數或欄數與人物及欄位不一致。")
    if any(value not in (0, 1) for row in values for value in row):
        raise ValueError("二元矩陣只接受 0 與 1。")
    masks = []
    for index in range(len(columns)):
        mask = 0
        for row_index, row in enumerate(values):
            if row[index]:
                mask |= 1 << row_index
        masks.append(mask)
    return masks


def _labels(mask, labels):
    return [labels[index] for index in range(len(labels)) if mask >> index & 1]


def enumerate_concepts(people, columns, values):
    """完整列舉所有閉合概念，回傳穩定的外延與意涵清單。"""
    people = list(people)
    columns = list(columns)
    attribute_masks = _masks(people, columns, values)
    all_people = (1 << len(people)) - 1
    all_attributes = (1 << len(columns)) - 1

    def intent_of(extent):
        if extent == 0:
            return all_attributes
        intent = 0
        for index, attribute_mask in enumerate(attribute_masks):
            if extent & ~attribute_mask == 0:
                intent |= 1 << index
        return intent

    def extent_of(intent):
        extent = all_people
        remaining = intent
        while remaining:
            bit = remaining & -remaining
            extent &= attribute_masks[bit.bit_length() - 1]
            if extent == 0:
                break
            remaining ^= bit
        return extent

    found = []

    def close_by_one(intent, start):
        extent = extent_of(intent)
        found.append((_labels(extent, people), _labels(intent, columns)))
        for index in range(start, len(columns)):
            bit = 1 << index
            if intent & bit:
                continue
            closed = intent_of(extent & attribute_masks[index])
            lower = bit - 1
            if (closed & lower) == (intent & lower):
                close_by_one(closed, index + 1)

    close_by_one(intent_of(all_people), 0)
    found.sort(key=lambda row: (len(row[0]), row[0], row[1]))
    return [
        {"id": index, "extent": extent, "intent": intent}
        for index, (extent, intent) in enumerate(found)
    ]
