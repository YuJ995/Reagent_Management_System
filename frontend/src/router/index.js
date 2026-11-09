import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../store/user'
import Layout from '../components/Layout.vue'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue'),
    meta: { title: '登录' },
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '仪表盘' } },
      { path: 'suppliers', name: 'suppliers', component: () => import('../views/SupplierList.vue'), meta: { title: '厂家信息管理', permission: 'suppliers' } },
      { path: 'materials', name: 'materials', component: () => import('../views/Materials.vue'), meta: { title: '材料信息', permission: 'materials' } },
      { path: 'qualified-suppliers', name: 'qualified-suppliers', component: () => import('../views/QualifiedSuppliers.vue'), meta: { title: '合格供应商一览表', permission: 'qualified-suppliers' } },
      { path: 'reagents', name: 'reagents', component: () => import('../views/ReagentList.vue'), meta: { title: '试剂品种', permission: 'reagents' } },
      { path: 'reagent-categories', name: 'reagent-categories', component: () => import('../views/ReagentCategoryList.vue'), meta: { title: '试剂分类', permission: 'reagent-categories' } },
      { path: 'storage-areas', name: 'storage-areas', component: () => import('../views/StorageArea.vue'), meta: { title: '库区管理', permission: 'storage-areas' } },
      { path: 'stock', name: 'stock', component: () => import('../views/StockList.vue'), meta: { title: '库存管理', permission: 'stock' } },
      { path: 'purchase-orders', name: 'purchase-orders', component: () => import('../views/PurchaseOrders.vue'), meta: { title: '采购订单', permission: 'purchase-orders' } },
      { path: 'stock-in', name: 'stock-in', component: () => import('../views/StockIn.vue'), meta: { title: '入库登记', permission: 'stock-in' } },
      { path: 'stock-out', name: 'stock-out', component: () => import('../views/StockOut.vue'), meta: { title: '出库登记', permission: 'stock-out' } },
      { path: 'stock-return', name: 'stock-return', component: () => import('../views/ReagentReturn.vue'), meta: { title: '试剂回退', permission: 'stock-return' } },
      { path: 'movements', name: 'movements', component: () => import('../views/MovementRecord.vue'), meta: { title: '出入库记录', permission: 'movements' } },
      { path: 'movement-details', name: 'movement-details', component: () => import('../views/MovementDetail.vue'), meta: { title: '出入库明细', permission: 'movement-details' } },
      { path: 'bills', name: 'bills', component: () => import('../views/Bills.vue'), meta: { title: '账单管理', permission: 'bills' } },
      { path: 'assessments', name: 'assessments', component: () => import('../views/Assessments.vue'), meta: { title: '供应商考察评价', permission: 'assessments' } },
      { path: 'users', name: 'users', component: () => import('../views/UserList.vue'), meta: { title: '用户管理', permission: 'users' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} - 试剂管理系统` : '试剂管理系统'
  const userStore = useUserStore()
  if (to.path !== '/login' && !userStore.isLoggedIn) {
    return { path: '/login' }
  }
  if (to.path === '/login' && userStore.isLoggedIn) {
    return { path: '/dashboard' }
  }
  const perm = to.meta.permission
  if (perm && !userStore.isAdmin && !userStore.permissions.includes(perm)) {
    ElMessage.warning('暂无该模块的访问权限，请联系管理员配置')
    return { path: '/dashboard' }
  }
  return true
})

export default router
