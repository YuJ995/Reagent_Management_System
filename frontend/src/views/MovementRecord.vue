<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="query.move_type" clearable style="width: 130px" @change="loadData">
        <el-option label="入库单" value="in" />
        <el-option label="出库单" value="out" />
        <el-option label="回退单" value="return" />
      </el-select>
      <el-select v-model="query.reagent_id" filterable clearable style="width: 220px" @change="loadData">
        <el-option v-for="r in reagents" :key="r.id" :label="`${r.name}（${r.spec || '-'}）`" :value="r.id" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        value-format="YYYY-MM-DD"
        style="width: 260px"
        @change="loadData"
      />
      <el-input
        v-model="query.keyword"
        clearable
        style="width: 180px"
        :prefix-icon="Search"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-table :data="filtered" v-loading="loading" stripe border row-key="id" @row-click="showDetail" class="clickable-table">
      <el-table-column prop="order_no" label="单号" width="150">
        <template #default="{ row }">
          <span style="font-weight: 600">{{ row.order_no }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" width="160">
        <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="类型" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="row.move_type === 'in' ? 'success' : 'danger'" size="small">
            {{ row.move_type === 'in' ? '入库单' : '出库单' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="来源/去向" min-width="140" show-overflow-tooltip>
        <template #default="{ row }">
          {{ row.move_type === 'in' ? (row.supplier_name || '-') : (row.use_dept || '-') }}
        </template>
      </el-table-column>
      <el-table-column prop="item_count" label="明细数" width="70" align="center" />
      <el-table-column prop="total_quantity" label="总数量" width="80" align="right" />
      <el-table-column prop="total_amount" label="总金额" width="90" align="right">
        <template #default="{ row }">￥{{ row.total_amount }}</template>
      </el-table-column>
      <el-table-column prop="operator_name" label="操作人" width="90" />
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
    </el-table>
    <el-empty v-if="!loading && !filtered.length" description="暂无单据" />

    <el-pagination
      v-model:current-page="page"
      :page-size="pageSize"
      :total="filtered.length"
      layout="total, prev, pager, next"
      style="margin-top: 14px; justify-content: flex-end"
      @current-change="() => {}"
    />

    <!-- 单据详情弹窗 -->
    <el-dialog v-model="detailVisible" :title="detailTitle" fullscreen destroy-on-close>
      <template v-if="detailRow">
        <div class="detail-head">
          <el-descriptions :column="4" size="small" border>
            <el-descriptions-item label="单号">{{ detailRow.order_no }}</el-descriptions-item>
            <el-descriptions-item label="类型">
              {{ { in: '入库单', out: '出库单', return: '回退单' }[detailRow.move_type] || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="时间">{{ fmtTime(detailRow.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="操作人">{{ detailRow.operator_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="来源/去向">
              {{ detailRow.move_type === 'in' ? (detailRow.supplier_name || '-') : (detailRow.return_date ? `回退（${detailRow.return_dest || '-'}）` : (detailRow.use_dept || '-')) }}
            </el-descriptions-item>
            <el-descriptions-item label="明细数">{{ detailRow.item_count }}</el-descriptions-item>
            <el-descriptions-item label="总数量">{{ detailRow.total_quantity }}</el-descriptions-item>
            <el-descriptions-item label="总金额">￥{{ detailRow.total_amount }}</el-descriptions-item>
          </el-descriptions>
          <el-descriptions v-if="detailRow.remark" :column="1" size="small" border style="margin-top: 10px">
            <el-descriptions-item label="备注">{{ detailRow.remark }}</el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="detail-title">
          <span>{{ { in: '入库明细', out: '出库明细', return: '回退明细' }[detailRow.move_type] || '明细' }}（共 {{ detailRow.items.length }} 行）</span>
          <el-button size="small" type="success" :icon="Download" :loading="exportingId === detailRow.id" @click="exportOrderDetail(detailRow)">导出明细</el-button>
        </div>
        <el-table :data="detailRow.items" size="small" border>
          <el-table-column prop="reagent_name" label="名称" min-width="180" show-overflow-tooltip />
          <el-table-column prop="reagent_spec" label="规格" width="120" show-overflow-tooltip>
            <template #default="{ row: it }">{{ it.reagent_spec || '-' }}</template>
          </el-table-column>
          <el-table-column prop="unit" label="单位" width="80" align="center">
            <template #default="{ row: it }">{{ it.unit || '-' }}</template>
          </el-table-column>
          <el-table-column prop="batch_no" label="批号" width="130" show-overflow-tooltip>
            <template #default="{ row: it }">{{ it.batch_no || '-' }}</template>
          </el-table-column>
          <el-table-column prop="production_date" label="生产日期" width="120">
            <template #default="{ row: it }">{{ it.production_date || '-' }}</template>
          </el-table-column>
          <el-table-column prop="expiry_date" label="有效期" width="120">
            <template #default="{ row: it }">
              <span :style="it.expiry_date && it.expiry_date < today ? 'color:#f56c6c;font-weight:600' : ''">
                {{ it.expiry_date || '-' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="数量" width="110" align="right">
            <template #default="{ row: it }">
              <span :style="detailRow.move_type === 'in' ? 'color:#52c41a' : 'color:#f56c6c'" style="font-weight:600">
                {{ detailRow.move_type === 'in' ? '+' : '-' }}{{ it.quantity }} {{ it.unit }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="unit_price" label="单价" width="90" align="right">
            <template #default="{ row: it }">{{ it.unit_price ?? '-' }}</template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="100" align="right">
            <template #default="{ row: it }">￥{{ it.amount }}</template>
          </el-table-column>
          <el-table-column prop="remark" label="备注" min-width="110" show-overflow-tooltip>
            <template #default="{ row: it }">{{ it.remark || '-' }}</template>
          </el-table-column>
        </el-table>
      </template>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Refresh, Search } from '@element-plus/icons-vue'
import { exportOrders, listOrders, reagentOptions } from '../api'

const list = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = 20
const dateRange = ref(null)
const reagents = ref([])
const exportingId = ref(null)
const today = new Date().toISOString().slice(0, 10)
const query = reactive({ move_type: '', reagent_id: null, keyword: '' })

// ---- 详情弹窗 ----
const detailVisible = ref(false)
const detailRow = ref(null)
const detailTitle = computed(() => {
  const t = detailRow.value ? { in: '入库单', out: '出库单', return: '回退单' }[detailRow.value.move_type] || '单据' : ''
  return `${t}详情`
})
const showDetail = (row) => {
  detailRow.value = row
  detailVisible.value = true
}

const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)

// 详情弹窗：导出该单明细（按单号精确匹配）
const exportOrderDetail = async (row) => {
  exportingId.value = row.id
  try {
    const blob = await exportOrders({ move_type: row.move_type, keyword: row.order_no })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${row.move_type === 'in' ? '入库' : row.move_type === 'return' ? '回退' : '出库'}明细_${row.order_no}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } finally {
    exportingId.value = null
  }
}

// 前端分页（接口一次返回）
const filtered = computed(() => {
  const start = (page.value - 1) * pageSize
  return list.value.slice(start, start + pageSize)
})

const loadData = async () => {
  loading.value = true
  try {
    const params = { ...query }
    delete params.reagent_id
    if (dateRange.value?.length === 2) {
      params.start = `${dateRange.value[0]} 00:00:00`
      params.end = `${dateRange.value[1]} 23:59:59`
    }
    let res = await listOrders(params)
    // 试剂过滤（按明细行匹配）
    if (query.reagent_id) {
      res = res.filter((o) => o.items.some((it) => it.reagent_id === query.reagent_id))
    }
    list.value = res
    page.value = 1
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  reagents.value = await reagentOptions()
  loadData()
})
</script>

<style scoped>
.clickable-table :deep(.el-table__row) {
  cursor: pointer;
}
.detail-head {
  margin-bottom: 14px;
}
.detail-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: #8a94a6;
  margin-bottom: 8px;
}
</style>
