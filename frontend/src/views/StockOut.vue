<template>
  <div class="page-card">
    <h3 style="margin-bottom: 16px">出库登记</h3>
        <div class="reg-panel">
          <el-form label-width="76px" class="reg-form">
            <el-form-item label="用途科室">
              <el-input v-model="form.use_dept" style="width: 220px" />
            </el-form-item>
            <el-form-item label="领用人">
              <el-input v-model="form.receiver" style="width: 180px" />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="form.remark" style="width: 220px" />
            </el-form-item>
            <el-form-item label="扫码">
              <el-input ref="scanRef" v-model="barcodeInput"
                clearable :prefix-icon="Search" style="width: 420px" @keyup.enter="scanBarcode" />
            </el-form-item>
          </el-form>
        </div>

        <div class="sub-title">
          <span>出库明细（批次与库存关联，数量不能超过该批次库存）</span>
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
                  <span>{{ b.batch_no || '（未填写批号）' }}</span>
                  <span style="float: right; color: #8a94a6; font-size: 12px">库存 {{ b.quantity }}</span>
                </el-option>
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="批次信息" min-width="150">
            <template #default="{ row }">
              <span v-if="row.selectedBatch" style="font-size: 12px; color: #8a94a6">
                产 {{ row.selectedBatch.production_date || '-' }} / 效 {{ row.selectedBatch.expiry_date || '-' }} / 库存 {{ row.selectedBatch.quantity }} {{ row.unit || '' }}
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
          <el-button type="primary" :loading="saving" :icon="Sell" @click="handleSubmit">确认出库（生成出库单）</el-button>
        </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Delete, Plus, Search, Sell } from '@element-plus/icons-vue'
import { createStockOutOrder, getReagentBatches, reagentByBarcode, reagentOptions } from '../api'

const saving = ref(false)
const form = reactive({ use_dept: '', receiver: '', remark: '' })

// 扫码
const barcodeInput = ref('')
const scanRef = ref()

const scanBarcode = async () => {
  const code = barcodeInput.value.trim()
  if (!code) return
  try {
    const r = await reagentByBarcode(code)
    // 每次扫码新增一行，支持同一试剂多个批号分别出库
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
  if (!rows.value.length) return ElMessage.warning('请先添加明细行')
  for (let i = 0; i < rows.value.length; i++) {
    const r = rows.value[i]
    const no = `第 ${i + 1} 行：`
    if (!r.reagent_id) return ElMessage.warning(`${no}请选择试剂`)
    if (!r.batch_no) return ElMessage.warning(`${no}必须选择出库批次`)
    const max = r.selectedBatch?.quantity ?? 0
    const qty = Number(r.quantity)
    if (!qty || qty <= 0) return ElMessage.warning(`${no}数量必须大于 0`)
    if (!Number.isInteger(qty)) return ElMessage.warning(`${no}数量必须是整数`)
    if (qty > max) return ElMessage.warning(`${no}批次「${r.batch_no}」库存不足，最大可出 ${Math.floor(max)}`)
  }
  saving.value = true
  try {
    const order = await createStockOutOrder({
      use_dept: form.use_dept,
      receiver: form.receiver,
      remark: form.remark,
      items: rows.value.map((r) => ({
        reagent_id: r.reagent_id, batch_no: r.batch_no || '',
        quantity: Number(r.quantity), unit_price: 0,
      })),
    })
    ElMessage.success(`出库成功，单号：${order.order_no}`)
    rows.value = []
    form.use_dept = ''
    form.receiver = ''
    form.remark = ''
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  addRow()
  searchReagent()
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
:deep(.err .el-input__wrapper) {
  box-shadow: 0 0 0 1px #f56c6c inset;
}
:deep(.err .el-input__inner) {
  color: #f56c6c;
}
</style>
