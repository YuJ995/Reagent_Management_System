<template>
  <div class="page-card">
    <h3 style="margin-bottom: 16px">入库登记</h3>
        <div class="reg-panel">
          <el-form label-width="60px" class="reg-form">
            <el-form-item label="订单" required>
              <el-select v-model="form.purchase_order_id" filterable placeholder="必选：选择要入库的订单"
                style="width: 420px" @change="onPoChange">
                <el-option v-for="o in poOptions" :key="o.id" :label="`${o.order_no}（${o.supplier_name}）`" :value="o.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="form.remark" style="width: 320px" />
            </el-form-item>
            <el-form-item label="扫码">
              <el-input ref="scanRef" v-model="barcodeInput"
                clearable :prefix-icon="Search" style="width: 460px" @keyup.enter="scanBarcode" />
            </el-form-item>
          </el-form>
          <el-alert v-if="selectedPo" type="info" :closable="false" show-icon style="margin: 0 0 12px">
            已关联采购订单 {{ selectedPo.order_no }}：试剂可选范围为该订单明细，入库后自动累计已入库数量并更新订单状态。
          </el-alert>
        </div>

        <div class="sub-title">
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
          <el-table-column label="批号" width="140">
            <template #default="{ row }">
              <el-select
                v-model="row.batch_no"
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                :class="{ 'err': !row.batch_no }"
                @change="() => onRowBatchChange(row)"
              >
                <el-option v-for="b in row.batchOptions" :key="b.batch_no" :value="b.batch_no" :label="b.batch_no" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="生产日期" width="135">
            <template #default="{ row }">
              <el-date-picker v-model="row.production_date" type="date" value-format="YYYY-MM-DD"
                style="width: 100%" @change="() => onRowProdChange(row)" />
            </template>
          </el-table-column>
          <el-table-column label="有效期至" width="135">
            <template #default="{ row }">
              <el-date-picker v-model="row.expiry_date" type="date" value-format="YYYY-MM-DD"
                style="width: 100%" :class="{ 'err': !row.expiry_date }" />
            </template>
          </el-table-column>
          <el-table-column label="数量" width="120">
            <template #default="{ row }">
              <el-input v-model="row.quantity" :class="{ 'err': !/^\d+$/.test(String(row.quantity ?? '').trim()) }" />
            </template>
          </el-table-column>
          <el-table-column label="单价" width="110">
            <template #default="{ row }">
              <el-input v-model="row.unit_price" />
            </template>
          </el-table-column>
          <el-table-column label="金额" width="90" align="right">
            <template #default="{ row }">{{ fmtAmount(toNum(row.quantity) * toNum(row.unit_price)) }}</template>
          </el-table-column>
          <el-table-column width="50" align="center">
            <template #default="{ $index }">
              <el-button type="danger" link :icon="Delete" @click="removeRow($index)" />
            </template>
          </el-table-column>
        </el-table>

        <div class="total-bar">
          <span>合计：{{ rows.length }} 行 / {{ fmtAmount(totalQuantity) }} 数量 / ￥{{ fmtAmount(totalAmount) }}</span>
          <el-button type="primary" :loading="saving" :icon="UploadFilled" @click="handleSubmit">确认入库（生成入库单）</el-button>
        </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Delete, Plus, Search, UploadFilled } from '@element-plus/icons-vue'
import { createStockInOrder, getReagentBatches, listPurchaseOrders, reagentByBarcode, reagentOptions } from '../api'

const saving = ref(false)
const form = reactive({ remark: '', purchase_order_id: '' })

// 采购订单（可关联入库）
const poOptions = ref([])
const loadPoOptions = async () => {
  try {
    const orders = await listPurchaseOrders({})
    poOptions.value = orders.filter((o) => o.status !== 'done')
  } catch {
    poOptions.value = []
  }
}
const selectedPo = computed(() => poOptions.value.find((o) => o.id === form.purchase_order_id) || null)
const orderReagentIds = computed(() => (selectedPo.value ? selectedPo.value.items.map((it) => it.reagent_id) : null))
const onPoChange = () => {
  searchReagent('')
  const po = selectedPo.value
  if (!po) return
  // 选择采购订单后自动带入订单待入库明细，用户只需核对/修改数量，填写批号与有效期
  rows.value = []
  let filled = 0
  po.items.forEach((it) => {
    const remaining = toNum(it.quantity) - toNum(it.received_quantity)
    if (remaining <= 0) return
    const row = newRow()
    row.reagent_id = it.reagent_id
    row.spec = it.spec || ''
    row.manufacturer_name = po.supplier_name || ''
    row.unit_price = it.unit_price != null ? String(it.unit_price) : ''
    row.quantity = String(remaining)
    if (!options.value.some((o) => o.id === it.reagent_id)) {
      options.value.unshift({ id: it.reagent_id, name: it.reagent_name, spec: it.spec, unit: it.unit, manufacturer_name: row.manufacturer_name, stock: 0 })
    }
    rows.value.push(row)
    filled++
  })
  if (filled) {
    ElMessage.success(`已带入订单 ${po.order_no} 的 ${filled} 项明细，默认数量=剩余待入库量，请核对数量并填写批号/有效期后提交`)
  } else {
    ElMessage.warning('该订单已全部入库完成，无需再入库')
  }
}

// 扫码
const barcodeInput = ref('')
const scanRef = ref()

const scanBarcode = async () => {
  const code = barcodeInput.value.trim()
  if (!code) return
  try {
    const r = await reagentByBarcode(code)
    if (orderReagentIds.value && !orderReagentIds.value.includes(r.id)) {
      ElMessage.warning(`试剂「${r.name}」不在所关联的采购订单 ${selectedPo.value.order_no} 中`)
      return
    }
    // 每次扫码新增一行，支持同一试剂多个批号分别入库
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

// 明细行
const rows = ref([])
const options = ref([])
const optLoading = ref(false)

const unitDays = { '天': 1, '月': 30, '年': 365 }

const fmtAmount = (v) => (Math.round(v * 100) / 100).toFixed(2)

const toNum = (v) => {
  const n = parseFloat(v)
  return Number.isFinite(n) ? n : 0
}

const totalQuantity = computed(() => rows.value.reduce((s, r) => s + toNum(r.quantity), 0))
const totalAmount = computed(() => rows.value.reduce((s, r) => s + toNum(r.quantity) * toNum(r.unit_price), 0))

const newRow = () => ({
  reagent_id: null, batch_no: '', production_date: '', expiry_date: '',
  quantity: '1', unit_price: '', shelf_life: 0, shelf_life_unit: '天',
  spec: '', manufacturer_name: '', batchOptions: [], scanned: false,
})
const addRow = () => rows.value.push(newRow())
const removeRow = (i) => rows.value.splice(i, 1)

const searchReagent = async (kw = '') => {
  optLoading.value = true
  try {
    const list = await reagentOptions({ keyword: kw })
    options.value = orderReagentIds.value
      ? list.filter((r) => orderReagentIds.value.includes(r.id))
      : list
  } finally {
    optLoading.value = false
  }
}

// 选中试剂后记录厂家与保质期，并加载该试剂已有库存批号（可选库存批号补货，也可直接输入新批号）
const onRowReagentChange = async (row, id, fallback) => {
  const r = options.value.find((o) => o.id === id) || fallback
  if (r && !options.value.some((o) => o.id === r.id) && (!orderReagentIds.value || orderReagentIds.value.includes(r.id))) options.value.unshift(r)
  row.reagent_id = id
  row.spec = r?.spec || ''
  row.manufacturer_name = r?.manufacturer_name || ''
  row.batch_no = ''
  row.production_date = ''
  row.expiry_date = ''
  row.batchOptions = []
  if (r) {
    row.shelf_life = r.shelf_life
    row.shelf_life_unit = r.shelf_life_unit
  }
  if (id) {
    try {
      row.batchOptions = await getReagentBatches(id)
    } catch {
      row.batchOptions = []
    }
  }
}

// 选择库存批次后自动带出该批次的生产日期与有效期（输入新批号则不自动填）
const onRowBatchChange = (row) => {
  const b = row.batchOptions.find((x) => x.batch_no === row.batch_no)
  if (b?.production_date) row.production_date = b.production_date
  if (b?.expiry_date) row.expiry_date = b.expiry_date
}

// 选择生产日期后按保质期自动计算有效期至
const onRowProdChange = (row) => {
  if (!row.production_date || !row.shelf_life) return
  const [y, m, d] = row.production_date.split('-').map(Number)
  const prod = new Date(y, m - 1, d)
  prod.setDate(prod.getDate() + row.shelf_life * (unitDays[row.shelf_life_unit] || 1))
  const yy = prod.getFullYear()
  const mm = String(prod.getMonth() + 1).padStart(2, '0')
  const dd = String(prod.getDate()).padStart(2, '0')
  row.expiry_date = `${yy}-${mm}-${dd}`
}

const handleSubmit = async () => {
  if (!form.purchase_order_id) return ElMessage.warning('没有采购订单不能入库，请先选择要入库的采购订单')
  if (!rows.value.length) return ElMessage.warning('请先添加明细行')
  const now = new Date()
  const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
  for (let i = 0; i < rows.value.length; i++) {
    const r = rows.value[i]
    const no = `第 ${i + 1} 行：`
    if (!r.reagent_id) return ElMessage.warning(`${no}请选择试剂`)
    const qty = Number(r.quantity)
    if (!qty || qty <= 0) return ElMessage.warning(`${no}数量必须大于 0`)
    if (!Number.isInteger(qty)) return ElMessage.warning(`${no}数量必须是整数`)
    if (r.expiry_date && r.expiry_date < todayStr) return ElMessage.warning(`${no}有效期 ${r.expiry_date} 早于今日，已过期不能入库`)
  }
  saving.value = true
  try {
    const order = await createStockInOrder({
      remark: form.remark,
      purchase_order_id: form.purchase_order_id,
      items: rows.value.map((r) => ({
        reagent_id: r.reagent_id,
        batch_no: r.batch_no || '',
        production_date: r.production_date || '', expiry_date: r.expiry_date || '',
        quantity: Number(r.quantity), unit_price: toNum(r.unit_price),
      })),
    })
    ElMessage.success(`入库成功，单号：${order.order_no}`)
    rows.value = []
    form.remark = ''
    form.purchase_order_id = ''
    loadPoOptions()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  addRow()
  searchReagent()
  loadPoOptions()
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
  justify-content: flex-start;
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
