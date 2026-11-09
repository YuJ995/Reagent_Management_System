<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '64px' : '210px'" class="aside">
      <div class="logo" @click="router.push('/dashboard')">
        <el-icon :size="22" color="#fff"><FirstAidKit /></el-icon>
        <span v-show="!collapsed" class="logo-text">试剂管理系统</span>
      </div>
      <el-menu
        :default-active="route.path"
        :collapse="collapsed"
        background-color="#001529"
        text-color="#c5cdd8"
        active-text-color="#ffffff"
        router
        class="menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <template #title>仪表盘</template>
        </el-menu-item>
        <el-sub-menu v-if="subVisible(['suppliers', 'materials', 'assessments', 'qualified-suppliers'])" index="supplier-menu">
          <template #title>
            <el-icon><OfficeBuilding /></el-icon>
            <span>厂家管理</span>
          </template>
          <el-menu-item v-if="hasPerm('suppliers')" index="/suppliers">厂家信息管理</el-menu-item>
          <el-menu-item v-if="hasPerm('materials')" index="/materials">材料信息</el-menu-item>
          <el-menu-item v-if="hasPerm('assessments')" index="/assessments">考察评价</el-menu-item>
          <el-menu-item v-if="hasPerm('qualified-suppliers')" index="/qualified-suppliers">合格供应商一览表</el-menu-item>
        </el-sub-menu>
        <el-menu-item v-if="hasPerm('purchase-orders')" index="/purchase-orders">
          <el-icon><ShoppingCart /></el-icon>
          <template #title>采购订单</template>
        </el-menu-item>
        <el-sub-menu v-if="subVisible(['reagents', 'reagent-categories', 'storage-areas'])" index="reagent-menu">
          <template #title>
            <el-icon><Box /></el-icon>
            <span>试剂管理</span>
          </template>
          <el-menu-item v-if="hasPerm('reagents')" index="/reagents">试剂品种</el-menu-item>
          <el-menu-item v-if="hasPerm('reagent-categories')" index="/reagent-categories">试剂分类</el-menu-item>
          <el-menu-item v-if="hasPerm('storage-areas')" index="/storage-areas">库区管理</el-menu-item>
        </el-sub-menu>
        <el-sub-menu v-if="subVisible(['stock', 'stock-in', 'stock-out', 'stock-return', 'movements', 'movement-details'])" index="inventory-menu">
          <template #title>
            <el-icon><Goods /></el-icon>
            <span>库存出入库</span>
          </template>
          <el-menu-item v-if="hasPerm('stock')" index="/stock">库存管理</el-menu-item>
          <el-menu-item v-if="hasPerm('stock-in')" index="/stock-in">入库登记</el-menu-item>
          <el-menu-item v-if="hasPerm('stock-out')" index="/stock-out">出库登记</el-menu-item>
          <el-menu-item v-if="hasPerm('stock-return')" index="/stock-return">试剂回退</el-menu-item>
          <el-menu-item v-if="hasPerm('movements')" index="/movements">出入库记录</el-menu-item>
          <el-menu-item v-if="hasPerm('movement-details')" index="/movement-details">出入库明细</el-menu-item>
        </el-sub-menu>
        <el-menu-item v-if="hasPerm('bills')" index="/bills">
          <el-icon><Money /></el-icon>
          <template #title>账单管理</template>
        </el-menu-item>
        <el-sub-menu v-if="subVisible(['users'])" index="system-menu">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item v-if="hasPerm('users')" index="/users">用户管理</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="collapsed = !collapsed">
            <Expand v-if="collapsed" />
            <Fold v-else />
          </el-icon>
          <span class="page-title">{{ route.meta.title }}</span>
        </div>
        <div class="header-right">
          <el-tooltip content="退出登录" placement="bottom">
            <div class="user-info" @click="handleLogout">
              <el-avatar :size="30" style="background:#409eff">
                {{ userStore.displayName.charAt(0) }}
              </el-avatar>
              <span class="user-name">{{ userStore.displayName }}</span>
              <el-icon><SwitchButton /></el-icon>
            </div>
          </el-tooltip>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useUserStore } from '../store/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const collapsed = ref(false)

// 模块权限：管理员拥有全部模块，普通员工仅可见已分配的模块
const hasPerm = (key) => userStore.isAdmin || userStore.permissions.includes(key)
const subVisible = (keys) => keys.some(hasPerm)

const handleLogout = async () => {
  await ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' })
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  height: 100%;
}
.aside {
  background: #001529;
  transition: width 0.25s;
  overflow-x: hidden;
}
.logo {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.logo-text {
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
}
.menu {
  border-right: none;
}
.menu :deep(.el-menu-item.is-active) {
  background: #1890ff;
}
.header {
  background: #fff;
  height: 56px;
  line-height: 56px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  z-index: 5;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.collapse-btn {
  font-size: 18px;
  cursor: pointer;
  color: #5a6b7f;
}
.page-title {
  font-size: 16px;
  font-weight: 600;
  color: #1f2d3d;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: #5a6b7f;
}
.user-name {
  font-size: 13px;
}
.main {
  padding: 16px;
  overflow-y: auto;
}
</style>
