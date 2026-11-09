<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="filters.supplier_id" placeholder="按厂家筛选" clearable style="width: 220px" @change="loadData">
        <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
      <el-select v-model="filters.status" placeholder="按结算状态筛选" clearable style="width: 140px" @change="loadData">
        <el-option label="未结" value="unsettled" />
        <el-option label="部分结算" value="partial" />
        <el-option label="已结" value="settled" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="账单号/厂家" clearable style="width: 200px" :prefix-icon="Search" @keyup.enter="loadData" @clear="loadData" />
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openCreate">生成账单</el-button>
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border row-key="id" @row-click="openDetail">
      <el-table-column prop="bill_no" label="账单号" width="160">
        <template #default="{ row }">
          <span style="font-weight: 600">{{ row.bill_no }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="supplier_name" label="厂家" min-width="180" show-overflow-tooltip />
      <el-table-column prop="purchase_order_no" label="采购订单" width="170">
        <template #default="{ row }">
          <span v-if="row.purchase_order_no" style="font-weight: 600">{{ row.purchase_order_no }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="批次行数" width="90" align="center" prop="item_count" />
      <el-table-column label="总数量" width="90" align="right">
        <template #default="{ row }">{{ row.total_quantity }}</template>
      </el-table-column>
      <el-table-column prop="total_amount" label="账单金额" width="110" align="right">
        <template #default="{ row }">￥{{ row.total_amount }}</template>
      </el-table-column>
      <el-table-column prop="settled_amount" label="已结算" width="100" align="right">
        <template #default="{ row }">￥{{ row.settled_amount }}</template>
      </el-table-column>
      <el-table-column prop="unpaid_amount" label="未结金额" width="110" align="right">
        <template #default="{ row }">
          <span :style="{ color: row.unpaid_amount > 0 ? '#f56c6c' : '#52c41a', fontWeight: 600 }">￥{{ row.unpaid_amount }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === 'settled' ? 'success' : row.status === 'partial' ? 'warning' : 'danger'" size="small">
            {{ { unsettled: '未结', partial: '部分结算', settled: '已结' }[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="settle_time" label="结清时间" width="150">
        <template #default="{ row }">{{ row.settle_time ? fmtTime(row.settle_time) : '-' }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="130" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="210" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; white-space: nowrap">
            <el-button size="small" type="primary" @click.stop="openDetail(row)">明细</el-button>
            <el-button size="small" type="warning" :disabled="row.status === 'settled'" @click.stop="openSettle(row)">结算</el-button>
            <el-button size="small" type="danger" @click.stop="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无账单" />

    <!-- 生成账单 -->
    <el-dialog v-model="createVisible" title="生成采购账单" width="820px" destroy-on-close>
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="厂家" required>
          <el-select v-model="createForm.supplier_id" filterable placeholder="选择厂家" style="width: 100%" @change="loadAvailableOrders">
            <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="采购订单" required v-if="createForm.supplier_id">
          <div class="available-wrap">
            <div class="available-tip">仅列出该厂家下已入库、且尚未生成账单的采购订单，一张订单对应一张账单</div>
            <el-select v-model="createForm.purchase_order_id" filterable placeholder="选择待结算的采购订单" style="width: 100%"
              :loading="availLoading" @change="onOrderChange">
              <el-option v-for="o in availableOrders" :key="o.id" :value="o.id"
                :label="`${o.order_no}（￥${o.total_amount}）`" />
            </el-select>
            <el-empty v-if="!availLoading && !availableOrders.length" description="该厂家暂无待生成账单的采购订单" />
            <div v-if="selectedOrder" class="available-sum">
              订单 {{ selectedOrder.order_no }}：明细 {{ selectedOrder.item_count }} 行 / 数量 {{ selectedOrder.total_quantity }} / 金额 ￥{{ selectedOrder.total_amount }}
            </div>
          </div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="createForm.remark" placeholder="可留空" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleCreate">生成</el-button>
      </template>
    </el-dialog>

    <!-- 账单明细 -->
    <el-dialog v-model="detailVisible" :title="`账单明细 - ${detailRow?.bill_no || ''}`" fullscreen destroy-on-close>
      <template v-if="detailRow">
        <el-descriptions :column="4" size="small" border style="margin-bottom: 14px">
          <el-descriptions-item label="厂家">{{ detailRow.supplier_name }}</el-descriptions-item>
          <el-descriptions-item label="采购订单">{{ detailRow.purchase_order_no || '-' }}</el-descriptions-item>
          <el-descriptions-item label="批次行数">{{ detailRow.item_count }}</el-descriptions-item>
          <el-descriptions-item label="账单金额">￥{{ detailRow.total_amount }}</el-descriptions-item>
        </el-descriptions>
        <div class="detail-title">关联入库批次（{{ detailRow.items.length }} 行）</div>
        <el-table :data="detailRow.items" size="small" border max-height="calc(100vh - 260px)">
          <el-table-column prop="order_no" label="入库单号" width="150">
            <template #default="{ row }"><span style="font-weight: 600">{{ row.order_no }}</span></template>
          </el-table-column>
          <el-table-column prop="in_time" label="入库时间" width="150">
            <template #default="{ row }">{{ fmtTime(row.in_time) }}</template>
          </el-table-column>
          <el-table-column prop="reagent_name" label="试剂" min-width="130" show-overflow-tooltip />
          <el-table-column prop="spec" label="规格" width="100" show-overflow-tooltip />
          <el-table-column prop="batch_no" label="批号" width="110" show-overflow-tooltip />
          <el-table-column prop="quantity" label="数量" width="90" align="right">
            <template #default="{ row }">{{ row.quantity }} {{ row.unit }}</template>
          </el-table-column>
          <el-table-column prop="unit_price" label="单价" width="90" align="right">
            <template #default="{ row }">￥{{ row.unit_price }}</template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="100" align="right">
            <template #default="{ row }">￥{{ row.amount }}</template>
          </el-table-column>
        </el-table>
      </template>
      <template #footer>
        <el-button type="warning" :disabled="detailRow?.status === 'settled'" @click="detailSettle">结算</el-button>
        <el-button type="danger" @click="detailDelete">删除</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 结算登记 -->
    <el-dialog v-model="settleVisible" title="结算登记" width="440px" destroy-on-close>
      <template v-if="settleRow">
        <el-descriptions :column="2" size="small" border style="margin-bottom: 14px">
          <el-descriptions-item label="账单号">{{ settleRow.bill_no }}</el-descriptions-item>
          <el-descriptions-item label="厂家">{{ settleRow.supplier_name }}</el-descriptions-item>
          <el-descriptions-item label="账单金额">￥{{ settleRow.total_amount }}</el-descriptions-item>
          <el-descriptions-item label="未结金额">￥{{ settleRow.unpaid_amount }}</el-descriptions-item>
        </el-descriptions>
        <el-form label-width="90px">
          <el-form-item label="本次结算金额" required>
            <el-input-number v-model="settleForm.amount" :min="0.01" :max="settleRow.unpaid_amount" :precision="2" style="width: 100%" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="settleForm.remark" placeholder="如：转账单号等" />
          </el-form-item>
        </el-form>
      </template>
      <template #footer>
        <el-button @click="settleVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSettle">确认结算</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import { billAvailableOrders, createBill, deleteBill, listBills, listSuppliers, settleBill } from '../api'

const list = ref([])
const suppliers = ref([])
const loading = ref(false)
const saving = ref(false)

const filters = reactive({ supplier_id: '', status: '', keyword: '' })

const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)

const loadSuppliers = async () => {
  suppliers.value = await listSuppliers({})
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {}
    if (filters.supplier_id) params.supplier_id = filters.supplier_id
    if (filters.status) params.status = filters.status
    if (filters.keyword) params.keyword = filters.keyword
    list.value = await listBills(params)
  } finally {
    loading.value = false
  }
}

// ---- 生成账单 ----
const createVisible = ref(false)
const createForm = reactive({ supplier_id: '', purchase_order_id: '', remark: '' })
const availableOrders = ref([])
const availLoading = ref(false)
const selectedOrder = ref(null)

const openCreate = () => {
  Object.assign(createForm, { supplier_id: '', purchase_order_id: '', remark: '' })
  availableOrders.value = []
  selectedOrder.value = null
  createVisible.value = true
}

const loadAvailableOrders = async (supplierId) => {
  if (!supplierId) return
  availLoading.value = true
  createForm.purchase_order_id = ''
  selectedOrder.value = null
  try {
    availableOrders.value = await billAvailableOrders(supplierId)
  } finally {
    availLoading.value = false
  }
}

const onOrderChange = (id) => {
  selectedOrder.value = availableOrders.value.find((o) => o.id === id) || null
}

const handleCreate = async () => {
  if (!createForm.supplier_id) return ElMessage.warning('请选择厂家')
  if (!createForm.purchase_order_id) return ElMessage.warning('请选择采购订单')
  saving.value = true
  try {
    const bill = await createBill({
      supplier_id: createForm.supplier_id,
      purchase_order_id: createForm.purchase_order_id,
      remark: createForm.remark,
    })
    ElMessage.success(`账单已生成：${bill.bill_no}`)
    createVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

// ---- 账单明细 ----
const detailVisible = ref(false)
const detailRow = ref(null)
const openDetail = (row) => {
  detailRow.value = row
  detailVisible.value = true
}

// 详情弹窗内操作
const detailSettle = () => {
  const row = detailRow.value
  if (!row) return
  detailVisible.value = false
  openSettle(row)
}

const detailDelete = async () => {
  const row = detailRow.value
  if (!row) return
  detailVisible.value = false
  await handleDelete(row)
}

// ---- 结算登记 ----
const settleVisible = ref(false)
const settleRow = ref(null)
const settleForm = reactive({ amount: null, remark: '' })

const openSettle = (row) => {
  settleRow.value = row
  settleForm.amount = row.unpaid_amount
  settleForm.remark = ''
  settleVisible.value = true
}

const handleSettle = async () => {
  if (!settleForm.amount || settleForm.amount <= 0) return ElMessage.warning('请输入本次结算金额')
  saving.value = true
  try {
    await settleBill(settleRow.value.id, { amount: settleForm.amount, remark: settleForm.remark })
    ElMessage.success('结算登记成功')
    settleVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

// ---- 删除 ----
const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除账单「${row.bill_no}」吗？`, '提示', { type: 'warning' })
  await deleteBill(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(() => {
  loadSuppliers()
  loadData()
})
</script>

<style scoped>
.detail-title {
  font-size: 13px;
  color: #8a94a6;
  margin-bottom: 8px;
}
.available-wrap {
  width: 100%;
}
.available-tip {
  font-size: 12px;
  color: #8a94a6;
  margin-bottom: 8px;
}
.available-sum {
  margin-top: 8px;
  font-size: 13px;
  color: #f56c6c;
  font-weight: 600;
}
</style>
