<template>
  <div class="page-card">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="回退登记" name="register">
        <h3 style="margin: 0 0 16px">试剂回退登记</h3>
        <div class="reg-panel">
          <el-form label-width="76px" class="reg-form">
            <el-form-item label="回退日期">
              <el-date-picker v-model="form.return_date" type="date" value-format="YYYY-MM-DD"
                style="width: 150px" />
            </el-form-item>
            <el-form-item label="回退去向">
              <el-radio-group v-model="form.return_dest">
                <el-radio-button value="返厂">返厂</el-radio-button>
                <el-radio-button value="销毁">销毁</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="经手人">
              <el-input v-model="form.receiver" style="width: 160px" />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="form.remark" style="width: 220px" />
            </el-form-item>
            <el-form-item label="扫码">
              <el-input ref="scanRef" v-model="barcodeInput"
                clearable :prefix-icon="Search" style="width: 380px" @keyup.enter="scanBarcode" />
            </el-form-item>
          </el-form>
        </div>

        <div class="sub-title">
          <span>回退明细（批次与库存关联；过期批次将红色标出，可正常回退）</span>
          <el-button type="primary" size="small" plain :icon="Plus" @click="addRow">添加明细行</el-button>
        </div>
        <el-table :data="rows" border size="small" :row-style="rowStyle">
          <el-table-column label="试剂" min-width="190">
            <template #default="{ row }">
              <el-select v-model="row.reagent_id" filterable remote :remote-method="searchReagent"
                :loading="optLoading" style="width: 100%" :disabled="row.scanned"
                @change="(v) => onRowReagentChange(row, v)">
                <el-option v-for="r in options" :key="r.id" :label="`${r.code ? '[' + r.code + '] ' : ''}${r.name}（${r.spec || '-'}）`" :value="r.id">
                  <span>{{ r.name }}</span>
                  <span style="float: right; color: #8a94a6; font-size: 12px">库存 {{ r.stock }}{{ r.unit }}</span>
                </el-option>
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="规格" width="130" show-overflow-tooltip>
            <template #default="{ row }">{{ row.spec || '-' }}</template>
          </el-table-column>
          <el-table-column label="厂家" min-width="140" show-overflow-tooltip>
            <template #default="{ row }">{{ row.manufacturer_name || '-' }}</template>
          </el-table-column>
          <el-table-column label="批号" width="150">
            <template #default="{ row }">
              <el-select v-model="row.batch_no" style="width: 100%" :disabled="!row.reagent_id"
                @change="() => onBatchChange(row)">
                <el-option v-for="b in row.batches" :key="b.batch_no" :value="b.batch_no" :disabled="b.quantity <= 0">
                  <span :style="isExpired(b.expiry_date) ? 'color:#f56c6c;font-weight:600' : ''">
                    {{ b.batch_no || '（未填写批号）' }}{{ isExpired(b.expiry_date) ? '（已过期）' : '' }}
                  </span>
                  <span style="float: right; color: #8a94a6; font-size: 12px">库存 {{ b.quantity }}</span>
                </el-option>
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="批次信息" min-width="170">
            <template #default="{ row }">
              <span v-if="row.selectedBatch" :style="isExpired(row.selectedBatch.expiry_date) ? 'font-size:12px;color:#f56c6c;font-weight:600' : 'font-size:12px;color:#8a94a6'">
                产 {{ row.selectedBatch.production_date || '-' }} / 效 {{ row.selectedBatch.expiry_date || '-' }} / 库存 {{ row.selectedBatch.quantity }} {{ row.unit || '' }}
                <template v-if="isExpired(row.selectedBatch.expiry_date)">（已过期）</template>
              </span>
              <span v-else style="color: #c0c4cc">未选批次</span>
            </template>
          </el-table-column>
          <el-table-column label="数量" width="120">
            <template #default="{ row }">
              <el-input v-model="row.quantity"
                :class="{ 'err': !/^\d+$/.test(String(row.quantity ?? '').trim()) }" />
            </template>
          </el-table-column>
          <el-table-column width="50" align="center">
            <template #default="{ $index }">
              <el-button type="danger" link :icon="Delete" @click="removeRow($index)" />
            </template>
          </el-table-column>
        </el-table>

        <div class="total-bar">
          <span>合计：{{ rows.length }} 行 / {{ fmtAmount(totalQuantity) }} 数量</span>
          <el-button type="warning" :loading="saving" :icon="Sell" @click="handleSubmit">确认回退（生成回退单）</el-button>
        </div>
      </el-tab-pane>

      <el-tab-pane label="回退记录" name="records">
        <div class="toolbar">
          <el-input v-model="recordKeyword" clearable style="width: 200px"
            :prefix-icon="Search" @keyup.enter="loadRecords" @clear="loadRecords" />
          <el-button type="primary" :icon="Search" @click="loadRecords">查询</el-button>
          <el-button :icon="Refresh" @click="loadRecords">刷新</el-button>
          <span style="flex: 1" />
          <el-button type="success" plain :icon="Download" :loading="exporting" :disabled="!selectedRows.length"
            @click="exportSelected">导出选中</el-button>
          <el-button type="success" :icon="Download" :loading="exporting" @click="exportAll">导出全部</el-button>
        </div>
        <el-table :data="records" v-loading="recordLoading" stripe border row-key="id" @selection-change="onSelectionChange">
          <el-table-column type="selection" width="45" />
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="expand-panel">
                <div class="expand-title">
                  <span>回退明细（共 {{ row.items.length }} 行，总数量 {{ row.total_quantity }}）</span>
                </div>
                <el-table :data="row.items" size="small" border>
                  <el-table-column prop="reagent_name" label="试剂" min-width="160" show-overflow-tooltip>
                    <template #default="{ row: it }">
                      {{ it.reagent_name }} <span style="color:#8a94a6">({{ it.reagent_spec }})</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="batch_no" label="批号" width="120" show-overflow-tooltip>
                    <template #default="{ row: it }">{{ it.batch_no || '-' }}</template>
                  </el-table-column>
                  <el-table-column prop="production_date" label="生产日期" width="110">
                    <template #default="{ row: it }">{{ it.production_date || '-' }}</template>
                  </el-table-column>
                  <el-table-column prop="expiry_date" label="有效期至" width="110">
                    <template #default="{ row: it }">
                      <span :style="it.expiry_date && it.expiry_date < today ? 'color:#f56c6c;font-weight:600' : ''">
                        {{ it.expiry_date || '-' }}
                      </span>
                    </template>
                  </el-table-column>
                  <el-table-column label="数量" width="100" align="right">
                    <template #default="{ row: it }">
                      <span style="color:#f56c6c;font-weight:600">-{{ it.quantity }} {{ it.unit }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="remark" label="备注" min-width="100" show-overflow-tooltip>
                    <template #default="{ row: it }">{{ it.remark || '-' }}</template>
                  </el-table-column>
                </el-table>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="return_date" label="回退日期" width="110" />
          <el-table-column prop="order_no" label="单号" width="150">
            <template #default="{ row }">
              <span style="font-weight: 600">{{ row.order_no }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="return_dest" label="回退去向" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="row.return_dest === '返厂' ? 'warning' : 'danger'" size="small">
                {{ row.return_dest }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="receiver" label="经手人" width="90" align="center">
            <template #default="{ row }">{{ row.receiver || '-' }}</template>
          </el-table-column>
          <el-table-column prop="item_count" label="明细数" width="70" align="center" />
          <el-table-column prop="total_quantity" label="总数量" width="80" align="right" />
          <el-table-column prop="operator_name" label="操作人" width="90" />
          <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
        </el-table>
        <el-empty v-if="!recordLoading && !records.length" description="暂无回退记录" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Delete, Download, Plus, Refresh, Search, Sell } from '@element-plus/icons-vue'
import { createStockReturnOrder, exportOrders, getReagentBatches, listOrders, reagentByBarcode, reagentOptions } from '../api'

const activeTab = ref('register')
const saving = ref(false)
const today = new Date().toISOString().slice(0, 10)

const isExpired = (d) => !!d && d < today

const form = reactive({
  return_date: today,
  return_dest: '销毁',
  receiver: '',
  remark: '',
})

// 扫码
const barcodeInput = ref('')
const scanRef = ref()

const scanBarcode = async () => {
  const code = barcodeInput.value.trim()
  if (!code) return
  try {
    const r = await reagentByBarcode(code)
    // 每次扫码新增一行，支持同一试剂多个批次分别回退
    addRow()
    const row = rows.value[rows.value.length - 1]
    await onRowReagentChange(row, r.id, r)
    row.scanned = true
    flashRow(row)
  } catch {
    ElMessage.warning(`未找到试剂码「${code}」对应的试剂，请先到试剂品种中维护试剂码`)
  } finally {
    barcodeInput.value = ''
    scanRef.value?.focus()
  }
}

const flashRow = (row) => {
  clearTimeout(row._flashTimer)
  row._flash = true
  row._flashTimer = setTimeout(() => { row._flash = false }, 1500)
}

const rowStyle = ({ row }) => (row._flash ? { background: '#fff7e6' } : {})

const rows = ref([])
const options = ref([])
const optLoading = ref(false)

const fmtAmount = (v) => (Math.round(v * 100) / 100).toFixed(2)

const toNum = (v) => {
  const n = parseFloat(v)
  return Number.isFinite(n) ? n : 0
}

const totalQuantity = computed(() => rows.value.reduce((s, r) => s + toNum(r.quantity), 0))

const newRow = () => ({ reagent_id: null, batch_no: '', quantity: '1', batches: [], selectedBatch: null, unit: '', spec: '', manufacturer_name: '', scanned: false })
const addRow = () => rows.value.push(newRow())
const removeRow = (i) => rows.value.splice(i, 1)

const searchReagent = async (kw = '') => {
  optLoading.value = true
  try {
    options.value = await reagentOptions({ keyword: kw })
  } finally {
    optLoading.value = false
  }
}

// 选中试剂后记录厂家并加载该试剂库存批次
const onRowReagentChange = async (row, id, fallback) => {
  const r = options.value.find((o) => o.id === id) || fallback
  if (r && !options.value.some((o) => o.id === r.id)) options.value.unshift(r)
  row.reagent_id = id
  row.spec = r?.spec || ''
  row.manufacturer_name = r?.manufacturer_name || ''
  row.batch_no = ''
  row.batches = []
  row.selectedBatch = null
  row.unit = r?.unit || ''
  if (id) {
    row.batches = await getReagentBatches(id)
    if (row.batches.length === 1) row.batch_no = row.batches[0].batch_no
    row.selectedBatch = row.batches.find((b) => b.batch_no === row.batch_no) || null
  }
}

// 批次变化时同步批次信息与数量上限
const onBatchChange = (row) => {
  row.selectedBatch = row.batches.find((b) => b.batch_no === row.batch_no) || null
  if (toNum(row.quantity) > (row.selectedBatch?.quantity ?? 0)) {
    row.quantity = String(Math.max(1, Math.floor(row.selectedBatch?.quantity || 1)))
  }
}

const handleSubmit = async () => {
  if (!form.return_date) return ElMessage.warning('请选择回退日期')
  if (!rows.value.length) return ElMessage.warning('请先添加明细行')
  for (let i = 0; i < rows.value.length; i++) {
    const r = rows.value[i]
    const no = `第 ${i + 1} 行：`
    if (!r.reagent_id) return ElMessage.warning(`${no}请选择试剂`)
    if (!r.batch_no) return ElMessage.warning(`${no}必须选择回退批次`)
    const max = r.selectedBatch?.quantity ?? 0
    const qty = Number(r.quantity)
    if (!qty || qty <= 0) return ElMessage.warning(`${no}数量必须大于 0`)
    if (!Number.isInteger(qty)) return ElMessage.warning(`${no}数量必须是整数`)
    if (qty > max) return ElMessage.warning(`${no}批次「${r.batch_no}」库存不足，最大可回退 ${Math.floor(max)}`)
  }
  saving.value = true
  try {
    const order = await createStockReturnOrder({
      return_date: form.return_date,
      return_dest: form.return_dest,
      receiver: form.receiver,
      remark: form.remark,
      items: rows.value.map((r) => ({
        reagent_id: r.reagent_id, batch_no: r.batch_no || '',
        quantity: Number(r.quantity), unit_price: 0,
      })),
    })
    ElMessage.success(`回退成功，单号：${order.order_no}`)
    rows.value = []
    form.receiver = ''
    form.remark = ''
    loadRecords()
  } finally {
    saving.value = false
  }
}

// 回退记录
const records = ref([])
const recordLoading = ref(false)
const recordKeyword = ref('')
const selectedRows = ref([])
const exporting = ref(false)

const loadRecords = async () => {
  recordLoading.value = true
  try {
    records.value = await listOrders({ move_type: 'return', keyword: recordKeyword.value })
  } finally {
    recordLoading.value = false
  }
}

const onSelectionChange = (rows) => {
  selectedRows.value = rows
}

const downloadExcel = async (params) => {
  exporting.value = true
  try {
    const blob = await exportOrders(params)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `试剂回退记录_${today}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } finally {
    exporting.value = false
  }
}

// 导出全部回退单
const exportAll = () => downloadExcel({ move_type: 'return' })

// 导出勾选的回退单
const exportSelected = () => {
  if (!selectedRows.value.length) return ElMessage.warning('请先勾选要导出的回退单')
  const ids = selectedRows.value.map((r) => r.id).join(',')
  downloadExcel({ move_type: 'return', order_ids: ids })
}

onMounted(async () => {
  addRow()
  searchReagent()
  loadRecords()
})
</script>

<style scoped>
.reg-panel {
  background: #f8fafc;
  border: 1px solid #eef1f5;
  border-radius: 8px;
  padding: 12px 16px 0;
  margin-bottom: 14px;
}
.reg-form {
  display: flex;
  flex-wrap: wrap;
}
.reg-form :deep(.el-form-item) {
  margin-right: 24px;
  margin-bottom: 12px;
}
.toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}
.sub-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 4px 0 10px;
  font-size: 13px;
  color: #8a94a6;
}
.total-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  font-size: 13px;
  color: #4a5568;
}
.expand-panel {
  padding: 8px 16px 12px 46px;
}
.expand-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: #8a94a6;
  margin-bottom: 8px;
}
:deep(.err .el-input__wrapper) {
  box-shadow: 0 0 0 1px #f56c6c inset;
}
:deep(.err .el-input__inner) {
  color: #f56c6c;
}
</style>
