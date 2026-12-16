import { Clock, Collection, Connection, Cpu, DocumentChecked, Grid, Share } from '@element-plus/icons-vue'
import ConceptLatticeIcon from './components/ConceptLatticeIcon.vue'
import InteractionGraphIcon from './components/InteractionGraphIcon.vue'

export const VIEW_SECTIONS = ['entities', 'tables', 'person-relations', 'relationship-analysis', 'graph']

export const sections = [
  { key: 'entities', label: '實體瀏覽', short: '實體', icon: Collection, group: '1 檢視資料' },
  { key: 'tables', label: '六張二元表', short: '二元表', icon: Grid },
  { key: 'person-relations', label: '人物間關係', short: '人物關係', icon: Connection },
  { key: 'relationship-analysis', label: '多重關係分析', short: '多重關係', icon: Share },
  { key: 'graph', label: '互動關係圖', short: '互動圖', icon: InteractionGraphIcon },
  { key: 'validation', label: '資料檢查', short: '檢查', icon: DocumentChecked, group: '2 資料檢查' },
  { key: 'inference', label: 'RDFS 推論', short: '推論', icon: Cpu, group: '3 分析' },
  { key: 'lattice', label: '初始概念格', short: '概念格', icon: ConceptLatticeIcon },
  { key: 'history', label: '版本歷史', short: '歷史', icon: Clock, group: '紀錄' },
]

export const tableSettings = {
  people: { title: '人物形式脈絡', row: '人物', column: '屬性', rowType: 'person' },
  courses: { title: '課程形式脈絡', row: '課程', column: '屬性', rowType: 'course' },
  communities: { title: '社團形式脈絡', row: '社團', column: '屬性', rowType: 'community' },
  enrollment: { title: '選修關係', row: '人物', column: '課程', relation: true, rowType: 'person' },
  teaching: { title: '教授關係', row: '人物', column: '課程', relation: true, rowType: 'person' },
  membership: { title: '社團參與關係', row: '人物', column: '社團', relation: true, rowType: 'person' },
}
