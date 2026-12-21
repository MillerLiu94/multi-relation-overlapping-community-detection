export const relationLabels = {
  R1: '共同修課',
  R2: '共同社團',
  R3: '朋友',
  R4: '生物親屬',
}

export const tableCatalog = {
  people: {
    title: '人物形式脈絡', comparisonTitle: '人物形式脈絡',
    row: '人物', column: '屬性', comparisonColumn: '欄位',
  },
  courses: {
    title: '課程形式脈絡', comparisonTitle: '課程形式脈絡',
    row: '課程', column: '屬性', comparisonColumn: '欄位',
  },
  communities: {
    title: '社團形式脈絡', comparisonTitle: '社團形式脈絡',
    row: '社團', column: '屬性', comparisonColumn: '欄位',
  },
  enrollment: {
    title: '選修關係', comparisonTitle: '選課關係脈絡',
    row: '人物', column: '課程', relation: true,
  },
  teaching: {
    title: '教授關係', comparisonTitle: '授課關係脈絡',
    row: '人物', column: '課程', relation: true,
  },
  membership: {
    title: '社團參與關係', comparisonTitle: '社團成員關係脈絡',
    row: '人物', column: '社團', relation: true,
  },
  person_pairs: {
    title: '人物配對關係脈絡', comparisonTitle: '人物配對關係脈絡',
    row: '人物配對', column: '關係類型',
  },
}

export const basicTableKeys = [
  'people', 'courses', 'communities', 'enrollment', 'teaching', 'membership',
]
