// 系统模块权限定义：key 与后端写操作拦截、路由 meta.permission、菜单项一一对应
export const PERMISSIONS = [
  { key: 'suppliers', label: '厂家信息管理' },
  { key: 'materials', label: '材料信息' },
  { key: 'assessments', label: '考察评价' },
  { key: 'qualified-suppliers', label: '合格供应商一览表' },
  { key: 'purchase-orders', label: '采购订单' },
  { key: 'reagents', label: '试剂品种' },
  { key: 'reagent-categories', label: '试剂分类' },
  { key: 'storage-areas', label: '库区管理' },
  { key: 'stock', label: '库存管理' },
  { key: 'stock-in', label: '入库登记' },
  { key: 'stock-out', label: '出库登记' },
  { key: 'stock-return', label: '试剂回退' },
  { key: 'movements', label: '出入库记录' },
  { key: 'movement-details', label: '出入库明细' },
  { key: 'bills', label: '账单管理' },
  { key: 'users', label: '用户管理' },
]

export const permLabel = (key) => PERMISSIONS.find((p) => p.key === key)?.label || key
