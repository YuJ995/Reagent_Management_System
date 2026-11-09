<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="query.move_type" clearable style="width: 120px">
        <el-option label="入库单" value="in" />
        <el-option label="出库单" value="out" />
      </el-select>
      <el-select v-model="query.reagent_id" filterable clearable style="width: 200px">
        <el-option v-for="r in reagents" :key="r.id" :label="`${r.name}（${r.spec || '-'}）`" :value="r.id" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        value-format="YYYY-MM-DD"
        style="width: 250px"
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
      <el-button :icon="Refresh" @click="reset">重置</el-button>
      <div class="spacer" />
      <el-button
        type="success"
        :icon="Download"
        :loading="exporting"
        :disabled="!selected.length"
        @click="handleExportSelected"
      >导出勾选{{ selected.length ? `（${selected.length}）` : '' }}</el-button>
      <el-button :icon="Download" :loading="exportingAll" @click="handleExport">导出全部</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" stripe border @selection-change="onSelectionChange">
      <el-table-column type="selection" width="42" />
      <el-table-column label="日期" min-width="96">
        <template #default="{ row }">{{ row.date }}</template>
      </el-table-column>
      <el-table-column prop="order_no" label="单号" min-width="128" show-overflow-tooltip>
        <template #default="{ row }">
          <span style="font-weight: 600">{{ row.order_no }}</span>
        </template>
      </el-table-column>
      <el-table-column label="标题" min-width="170" show-overflow-tooltip>
        <template #default="{ row }">
          {{ row.reagent_name }}
          <span style="color: #8a94a6">({{ row.reagent_spec || '-' }})</span>
        </template>
      </el-table-column>
      <el-table-column label="类型" width="76" align="center">
        <template #default="{ row }">
          <el-tag :type="{ in: 'success', out: 'danger', return: 'warning' }[row.move_type] || 'info'" size="small">
            {{ { in: '入库', out: '出库', return: '回退' }[row.move_type] || row.move_type }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="厂家" min-width="130" show-overflow-tooltip>
        <template #default="{ row }">{{ row.move_type === 'in' ? (row.supplier_name || '-') : '—' }}</template>
      </el-table-column>
      <el-table-column prop="batch_no" label="批号" min-width="104" show-overflow-tooltip>
        <template #default="{ row }">{{ row.batch_no || '-' }}</template>
      </el-table-column>
      <el-table-column label="数量" min-width="116" align="right">
        <template #default="{ row }">
          <span :style="{ color: row.move_type === 'in' ? '#52c41a' : '#f56c6c', fontWeight: 600 }">
            {{ row.move_type === 'in' ? '+' : '-' }}{{ row.quantity }} {{ row.unit }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="unit_price" label="单价" min-width="92" align="right" />
      <el-table-column prop="amount" label="金额" min-width="104" align="right">
        <template #default="{ row }">￥{{ row.amount }}</template>
      </el-table-column>
      <el-table-column label="入库人" width="80" align="center">
        <template #default="{ row }">{{ row.move_type === 'in' ? row.operator_name : '—' }}</template>
      </el-table-column>
      <el-table-column label="领用人签字" width="100" align="center">
        <template #default="{ row }">
          <span v-if="(row.move_type === 'out' || row.move_type === 'return') && row.receiver">{{ row.receiver }}</span>
          <span v-else-if="row.move_type === 'out' || row.move_type === 'return'" style="color: #c0c4cc">（签字）</span>
          <span v-else style="color: #c0c4cc">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="use_dept" label="去向科室/回退去向" min-width="120" show-overflow-tooltip>
        <template #default="{ row }">
          {{ row.move_type === 'out' ? (row.use_dept || '-') : row.move_type === 'return' ? (row.return_dest || '-') : '-' }}
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="90" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !rows.length" description="暂无明细" />

    <div class="footer">
      <span class="summary">
        共 {{ totalCount }} 条明细{{ totalAmount ? `，合计金额 ￥${fmtAmount(totalAmount)}` : '' }}
      </span>
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="totalCount"
        layout="total, prev, pager, next"
        @current-change="() => {}"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Refresh, Search } from '@element-plus/icons-vue'
import { exportOrders, listOrders, reagentOptions } from '../api'

const allRows = ref([])
const loading = ref(false)
const exporting = ref(false)
const exportingAll = ref(false)
const selected = ref([])
const page = ref(1)
const pageSize = 20
const dateRange = ref(null)
const reagents = ref([])
const query = reactive({ move_type: '', reagent_id: null, keyword: '' })

const fmtAmount = (v) => (Math.round(v * 100) / 100).toFixed(2)
const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)

const totalCount = computed(() => allRows.value.length)
const totalAmount = computed(() => allRows.value.reduce((s, r) => s + (r.amount || 0), 0))
const rows = computed(() => {
  const start = (page.value - 1) * pageSize
  return allRows.value.slice(start, start + pageSize)
})

const buildParams = () => {
  const params = { move_type: query.move_type, reagent_id: query.reagent_id, keyword: query.keyword }
  if (dateRange.value?.length === 2) {
    params.start = `${dateRange.value[0]} 00:00:00`
    params.end = `${dateRange.value[1]} 23:59:59`
  }
  return params
}

// 单据列表 → 展平为明细行
const loadData = async () => {
  loading.value = true
  try {
    const orders = await listOrders(buildParams())
    allRows.value = orders.flatMap((o) =>
      o.items.map((it) => ({
        order_id: o.id,
        order_no: o.order_no,
        date: o.return_date || fmtTime(o.created_at).slice(0, 10),
        move_type: o.move_type,
        reagent_name: it.reagent_name,
        reagent_spec: it.reagent_spec,
        supplier_name: it.supplier_name,
        batch_no: it.batch_no,
        quantity: it.quantity,
        unit: it.unit,
        unit_price: it.unit_price,
        amount: it.amount,
        operator_name: o.operator_name,
        use_dept: o.use_dept,
        return_dest: o.return_dest,
        receiver: o.receiver,
        remark: it.remark || o.remark,
      }))
    )
    page.value = 1
  } finally {
    loading.value = false
  }
}

const reset = () => {
  query.move_type = ''
  query.reagent_id = null
  query.keyword = ''
  dateRange.value = null
  loadData()
}

// 勾选导出：按勾选明细所属单据导出
const onSelectionChange = (rows) => {
  selected.value = rows
}
const handleExportSelected = async () => {
  const orderIds = [...new Set(selected.value.map((r) => r.order_id))]
  if (!orderIds.length) return
  exporting.value = true
  try {
    const blob = await exportOrders({ order_ids: orderIds.join(',') })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `试剂出入库明细_勾选${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } finally {
    exporting.value = false
  }
}

const handleExport = async () => {
  exportingAll.value = true
  try {
    const blob = await exportOrders(buildParams())
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `试剂出入库明细表_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } finally {
    exportingAll.value = false
  }
}

onMounted(async () => {
  reagents.value = await reagentOptions()
  loadData()
})
</script>

<style scoped>
.footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
}
.summary {
  font-size: 13px;
  color: #4a5568;
}
</style>
