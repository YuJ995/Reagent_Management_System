<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="filters.supplier_id" placeholder="按厂家筛选" clearable style="width: 220px" @change="loadData">
        <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
      <el-select v-model="filters.status" placeholder="按状态筛选" clearable style="width: 140px" @change="loadData">
        <el-option label="待入库" value="open" />
        <el-option label="部分入库" value="partial" />
        <el-option label="已入库完成" value="done" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="订单号/厂家" clearable style="width: 200px" :prefix-icon="Search"
        @keyup.enter="loadData" @clear="loadData" />
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openCreate">新建采购订单</el-button>
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="order_no" label="订单号" width="170">
        <template #default="{ row }"><span style="font-weight: 600">{{ row.order_no }}</span></template>
      </el-table-column>
      <el-table-column prop="supplier_name" label="厂家" min-width="170" show-overflow-tooltip />
      <el-table-column prop="order_date" label="订单日期" width="110">
        <template #default="{ row }">{{ row.order_date || '-' }}</template>
      </el-table-column>
      <el-table-column label="明细数" width="90" align="center" prop="items.length" />
      <el-table-column prop="total_amount" label="订单金额" width="120" align="right">
        <template #default="{ row }">￥{{ row.total_amount }}</template>
      </el-table-column>
      <el-table-column label="状态" width="120" align="center">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="160">
        <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; white-space: nowrap">
            <el-button size="small" type="primary" @click="openDetail(row)">详情</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无采购订单" />

    <!-- 新建采购订单 -->
    <el-dialog v-model="createVisible" title="新建采购订单" fullscreen destroy-on-close>
      <el-form :model="createForm" label-width="80px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="厂家" required>
              <el-select v-model="createForm.supplier_id" filterable placeholder="选择厂家" style="width: 100%"
                @change="onSupplierChange">
                <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="订单日期">
              <el-date-picker v-model="createForm.order_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="明细" required>
          <el-table :data="createForm.items" size="small" border>
            <el-table-column label="试剂" min-width="220">
              <template #default="{ row }">
                <el-select v-model="row.reagent_id" filterable placeholder="选择试剂" style="width: 100%"
                  @change="onReagentChange(row)">
                  <el-option v-for="r in supplierReagents" :key="r.id" :label="`${r.name}（${r.spec || '无规格'}）`" :value="r.id" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="数量" width="110">
              <template #default="{ row }">
                <el-input-number v-model="row.quantity" :min="1" :step="1" controls-position="right" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="单位" width="80">
              <template #default="{ row }">{{ row.unit }}</template>
            </el-table-column>
            <el-table-column label="单价" width="130">
              <template #default="{ row }">
                <el-input-number v-model="row.unit_price" :min="0" :precision="2" :step="1" controls-position="right"
                  style="width: 100%" @change="recalc" />
              </template>
            </el-table-column>
            <el-table-column label="金额" width="110" align="right">
              <template #default="{ row }">￥{{ (row.quantity * row.unit_price).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column label="" width="60" align="center">
              <template #default="{ $index }">
                <el-button size="small" type="danger" link @click="removeItem($index)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" plain :disabled="!createForm.supplier_id" @click="addItem">添加试剂行</el-button>
          <span style="margin-left: auto; font-weight: 600; color: #409eff">
            合计：￥{{ totalAmount }}
          </span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="createForm.remark" placeholder="可留空" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleCreate">保存</el-button>
      </template>
    </el-dialog>

    <!-- 订单详情 -->
    <el-dialog v-model="detailVisible" :title="`采购订单 - ${detail?.order_no || ''}`" width="860px" destroy-on-close>
      <template v-if="detail">
        <el-descriptions :column="3" size="small" border style="margin-bottom: 14px">
          <el-descriptions-item label="厂家">{{ detail.supplier_name }}</el-descriptions-item>
          <el-descriptions-item label="订单日期">{{ detail.order_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusType(detail.status)" size="small">{{ statusText(detail.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="订单金额">￥{{ detail.total_amount }}</el-descriptions-item>
          <el-descriptions-item label="明细数">{{ detail.items.length }}</el-descriptions-item>
          <el-descriptions-item label="备注">{{ detail.remark || '-' }}</el-descriptions-item>
        </el-descriptions>
        <el-table :data="detail.items" size="small" border>
          <el-table-column prop="reagent_name" label="试剂" min-width="200" show-overflow-tooltip />
          <el-table-column prop="spec" label="规格" width="120" show-overflow-tooltip />
          <el-table-column prop="quantity" label="数量" width="90" align="right">
            <template #default="{ row }">{{ row.quantity }} {{ row.unit }}</template>
          </el-table-column>
          <el-table-column prop="unit_price" label="单价" width="90" align="right">
            <template #default="{ row }">￥{{ row.unit_price }}</template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="100" align="right">
            <template #default="{ row }">￥{{ row.amount }}</template>
          </el-table-column>
          <el-table-column label="已入库" width="110" align="right">
            <template #default="{ row }">
              <span :style="{ color: row.received_quantity >= row.quantity ? '#52c41a' : '#f56c6c' }">
                {{ row.received_quantity }} / {{ row.quantity }}
              </span>
            </template>
          </el-table-column>
        </el-table>
        <el-alert v-if="detail.status !== 'done'" type="info" :closable="false" show-icon
          title="该订单可在「入库单」创建时关联，入库后自动累计已入库数量并更新状态。" style="margin-top: 14px" />
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import { createPurchaseOrder, deletePurchaseOrder, listPurchaseOrders, listSuppliers, reagentOptions } from '../api'

const list = ref([])
const suppliers = ref([])
const allReagents = ref([])
const loading = ref(false)
const saving = ref(false)

const filters = reactive({ supplier_id: '', status: '', keyword: '' })

const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)

const statusText = (s) => ({ open: '待入库', partial: '部分入库', done: '已入库完成' }[s] || s)
const statusType = (s) => ({ open: 'warning', partial: 'warning', done: 'success' }[s] || 'info')

const loadData = async () => {
  loading.value = true
  try {
    const params = {}
    if (filters.supplier_id) params.supplier_id = filters.supplier_id
    if (filters.status) params.status = filters.status
    if (filters.keyword) params.keyword = filters.keyword
    list.value = await listPurchaseOrders(params)
  } finally {
    loading.value = false
  }
}

const loadBase = async () => {
  suppliers.value = await listSuppliers({})
  allReagents.value = await reagentOptions({})
}

// ---- 新建 ----
const createVisible = ref(false)
const createForm = reactive({ supplier_id: '', order_date: '', remark: '', items: [] })

const supplierReagents = computed(() =>
  allReagents.value.filter((r) => r.manufacturer_id === createForm.supplier_id)
)

const totalAmount = computed(() =>
  createForm.items.reduce((s, r) => s + r.quantity * r.unit_price, 0).toFixed(2)
)

const openCreate = () => {
  createForm.supplier_id = ''
  createForm.order_date = ''
  createForm.remark = ''
  createForm.items = []
  createVisible.value = true
}

const onSupplierChange = () => {
  createForm.items = []
}

const onReagentChange = (row) => {
  const r = allReagents.value.find((x) => x.id === row.reagent_id)
  row.unit = r ? r.unit : ''
  row.unit_price = 0
}

const addItem = () => {
  createForm.items.push({ reagent_id: '', quantity: 1, unit_price: 0, unit: '' })
}

const removeItem = (i) => {
  createForm.items.splice(i, 1)
}

const recalc = () => {}

const handleCreate = async () => {
  if (!createForm.supplier_id) return ElMessage.warning('请选择厂家')
  if (!createForm.items.length) return ElMessage.warning('请添加至少一个试剂明细')
  for (const it of createForm.items) {
    if (!it.reagent_id) return ElMessage.warning('存在未选择试剂的明细行')
  }
  saving.value = true
  try {
    await createPurchaseOrder({
      supplier_id: createForm.supplier_id,
      order_date: createForm.order_date,
      remark: createForm.remark,
      items: createForm.items.map(({ reagent_id, quantity, unit_price }) => ({ reagent_id, quantity, unit_price })),
    })
    ElMessage.success('采购订单已创建')
    createVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

// ---- 详情 / 删除 ----
const detailVisible = ref(false)
const detail = ref(null)

const openDetail = (row) => {
  detail.value = row
  detailVisible.value = true
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除采购订单 ${row.order_no}？`, '提示', { type: 'warning' })
  await deletePurchaseOrder(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(() => {
  loadBase()
  loadData()
})
</script>
