<template>
  <div class="page-card">
    <div class="toolbar">
      <el-input
        v-model="query.keyword"
        clearable
        style="width: 240px"
        :prefix-icon="Search"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-select v-model="query.manufacturer_id" clearable style="width: 200px" @change="loadData">
        <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
      <el-select v-model="query.area_id" clearable style="width: 150px" @change="loadData">
        <el-option v-for="a in areas" :key="a.id" :label="a.name" :value="a.id" />
      </el-select>
      <el-select v-model="query.is_medical" clearable style="width: 140px" @change="loadData">
        <el-option label="是" :value="true" />
        <el-option label="否" :value="false" />
      </el-select>
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openEdit()">新增试剂</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="code" label="编码" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.code || '-' }}</template>
      </el-table-column>
      <el-table-column prop="barcode" label="条码" width="140" show-overflow-tooltip>
        <template #default="{ row }">{{ row.barcode || '-' }}</template>
      </el-table-column>
      <el-table-column prop="name" label="试剂名称" min-width="170" show-overflow-tooltip />
      <el-table-column prop="spec" label="规格" width="120" show-overflow-tooltip />
      <el-table-column prop="manufacturer_name" label="生产厂家" min-width="160" show-overflow-tooltip />
      <el-table-column prop="category" label="分类" width="100" />
      <el-table-column prop="storage_env" label="存放环境" width="110" />
      <el-table-column prop="area_name" label="库区" width="90" />
      <el-table-column label="医疗器械" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_medical ? 'danger' : 'info'" size="small">
            {{ row.is_medical ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="stock_quantity" label="库存" width="90" align="right">
        <template #default="{ row }">
          <span :style="row.stock_quantity <= row.min_stock && row.min_stock > 0 ? 'color:#f56c6c;font-weight:600' : ''">
            {{ row.stock_quantity }} {{ row.unit }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="保质期预警" width="130" fixed="right">
        <template #default="{ row }">
          <template v-if="row.expiry_alert_count > 0">
            <el-tooltip placement="top">
              <template #content>
                <div style="font-size: 12px; line-height: 1.8">
                  <div v-for="b in row.expiry_alert_batches" :key="b.batch_no">
                    批号 {{ b.batch_no || '-' }}（有效期 {{ b.expiry_date || '-' }}）：
                    <span :style="b.remaining_days < 0 ? 'color:#f56c6c;font-weight:600' : 'color:#faad14;font-weight:600'">
                      {{ b.remaining_days < 0 ? `已过期 ${-b.remaining_days} 天` : `剩 ${b.remaining_days} 天` }}
                    </span> / 库存 {{ b.quantity }}
                  </div>
                </div>
              </template>
              <el-tag :type="row.expiry_alert_batches.some((b) => b.remaining_days < 0) ? 'danger' : 'warning'" size="small">
                {{ row.expiry_alert_batches.some((b) => b.remaining_days < 0) ? '过期' : '临期' }}{{ row.expiry_alert_count }} 批
              </el-tag>
            </el-tooltip>
          </template>
          <span v-else style="color: #c0c4cc">正常</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; align-items: center; white-space: nowrap">
            <el-button size="small" type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-tooltip :content="row.stock_quantity > 0 ? `库存为 ${row.stock_quantity} ${row.unit}，清空库存后才能删除` : ''" :disabled="row.stock_quantity <= 0">
              <span>
                <el-button size="small" type="danger" :icon="Delete" :disabled="row.stock_quantity > 0" @click="handleDelete(row)">删除</el-button>
              </span>
            </el-tooltip>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无试剂，请先新增" />

    <el-dialog v-model="editVisible" :title="editing.id ? '编辑试剂' : '新增试剂'" width="900px" destroy-on-close>
      <el-form ref="editFormRef" :model="editing" :rules="editRules" label-width="120px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="试剂编码" prop="code">
              <el-input v-model="editing.code" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="试剂码">
              <el-input v-model="editing.barcode" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="试剂名称" prop="name">
              <el-input v-model="editing.name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="规格型号">
              <el-input v-model="editing.spec" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="CAS号">
              <el-input v-model="editing.cas_no" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计量单位">
              <el-select v-model="editing.unit" style="width: 100%">
                <el-option v-for="u in units" :key="u" :label="u" :value="u" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="试剂分类">
              <el-select v-model="editing.category" style="width: 100%">
                <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.name" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生产厂家" prop="manufacturer_id">
              <el-select v-model="editing.manufacturer_id" filterable style="width: 100%">
                <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="存放环境">
              <el-select v-model="editing.storage_env" style="width: 100%">
                <el-option v-for="e in envs" :key="e" :label="e" :value="e" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="存放库区" prop="area_id">
              <el-select v-model="editing.area_id" style="width: 100%">
                <el-option v-for="a in areas" :key="a.id" :label="`${a.name}（${a.temp_range}）`" :value="a.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否医疗器械">
              <el-switch v-model="editing.is_medical" active-text="是" inactive-text="否" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存预警下限">
              <el-input-number v-model="editing.min_stock" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="保质期预警天数">
              <el-input-number v-model="editing.expiry_alert_days" :min="0" :step="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="保质期">
              <div style="display: flex; width: 100%">
                <el-input-number v-model="editing.shelf_life" :min="0" :step="1" style="flex: 1" />
                <el-select v-model="editing.shelf_life_unit" style="width: 100px; margin-left: 8px">
                  <el-option v-for="u in lifeUnits" :key="u" :label="u" :value="u" />
                </el-select>
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item>
              <div class="form-tip">该品种库存批号剩余天数小于此值时在列表/仪表盘预警（含已过期），0=不预警</div>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="editing.remark" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <template v-if="editing.id && editing.is_medical">
        <el-divider content-position="left">医疗器械材料（PDF，重新上传自动覆盖原文件）</el-divider>
        <div v-for="t in docTypes" :key="t" class="doc-row" style="display: flex; align-items: center; gap: 10px; margin-bottom: 8px">
          <span class="doc-type" style="width: 110px; font-weight: 600; color: #4a5568; flex-shrink: 0">{{ t }}</span>
          <template v-if="docMap[t]">
            <span class="doc-file" :title="docMap[t].file_name" style="max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ docMap[t].file_name }}</span>
            <span class="doc-size" style="color: #8a94a6; font-size: 12px">{{ formatSize(docMap[t].file_size) }}</span>
            <el-button size="small" link type="primary" :icon="View" @click="previewDoc(docMap[t])">预览</el-button>
            <el-button size="small" link type="danger" @click="removeDoc(docMap[t])">删除</el-button>
          </template>
          <el-upload :show-file-list="false" accept=".pdf" :disabled="!!uploading" :http-request="(o) => uploadDoc(t, o)">
            <el-button size="small" type="primary" plain :loading="uploading === t">
              {{ docMap[t] ? '替换文件' : '上传文件' }}
            </el-button>
          </el-upload>
        </div>
      </template>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>

  <DocPreview ref="previewRef" />
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Edit, Plus, Search, View } from '@element-plus/icons-vue'
import { createReagent, deleteReagent, deleteReagentDocument, listReagentCategories, listReagentDocuments, listReagents, listStorageAreas, listSuppliers, nextReagentCode, reagentDocumentUrl, updateReagent, uploadReagentDocument } from '../api'
import DocPreview from '../components/DocPreview.vue'

const previewRef = ref()

const docTypes = ['说明书', '医疗器械注册证', '质检报告', '外包装图片']
const docMap = reactive({})
const uploading = ref('')

const loadDocs = async (id) => {
  for (const t of docTypes) delete docMap[t]
  try {
    for (const d of await listReagentDocuments(id)) docMap[d.doc_type] = d
  } catch {
    /* 忽略 */
  }
}

const uploadDoc = async (type, options) => {
  const fd = new FormData()
  fd.append('file', options.file)
  fd.append('doc_type', type)
  fd.append('doc_name', type)
  fd.append('replace', 'true')
  uploading.value = type
  try {
    await uploadReagentDocument(editing.id, fd)
    ElMessage.success(`${type} 上传成功`)
    await loadDocs(editing.id)
  } catch (e) {
    ElMessage.error(e?.message || '上传失败')
  } finally {
    uploading.value = ''
  }
}

const removeDoc = async (doc) => {
  await ElMessageBox.confirm(`确定删除「${doc.file_name}」吗？`, '提示', { type: 'warning' })
  await deleteReagentDocument(doc.id)
  ElMessage.success('已删除')
  loadDocs(editing.id)
}

const previewDoc = (doc) => {
  previewRef.value.open({
    url: reagentDocumentUrl(doc.id),
    title: `${doc.doc_name} - ${doc.file_name}`,
    fileName: doc.file_name,
  })
}

const formatSize = (bytes) => {
  if (!bytes) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

const units = ['盒', '支', '瓶', '袋', '桶', '套', '片', 'mL', 'g']
const categories = ref([])
const envs = ['常温', '阴凉', '冷藏 2~8℃', '冷冻 -20℃', '冷冻 -80℃', '避光']
const lifeUnits = ['天', '月', '年']

const list = ref([])
const suppliers = ref([])
const areas = ref([])
const loading = ref(false)
const query = reactive({ keyword: '', manufacturer_id: null, area_id: null, is_medical: null })

const loadData = async () => {
  loading.value = true
  try {
    const params = { ...query }
    if (params.manufacturer_id === null) delete params.manufacturer_id
    if (params.area_id === null) delete params.area_id
    if (params.is_medical === null) delete params.is_medical
    list.value = await listReagents(params)
  } finally {
    loading.value = false
  }
}

const loadOptions = async () => {
  ;[suppliers.value, areas.value, categories.value] = await Promise.all([
    listSuppliers(), listStorageAreas(), listReagentCategories(),
  ])
}

// ---- 编辑 ----
const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref()
const emptyForm = {
  id: null, code: '', barcode: '', name: '', spec: '', cas_no: '', unit: '盒', category: '诊断试剂',
  manufacturer_id: null, storage_env: '常温', area_id: null, is_medical: true,
  min_stock: 0, expiry_alert_days: 0, shelf_life: 0, shelf_life_unit: '天', remark: '',
}
const editing = reactive({ ...emptyForm })
const editRules = {
  code: [{ required: true, message: '请输入试剂编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入试剂名称', trigger: 'blur' }],
  manufacturer_id: [{ required: true, message: '请选择生产厂家', trigger: 'change' }],
  area_id: [{ required: true, message: '请选择库区', trigger: 'change' }],
}

const openEdit = async (row) => {
  Object.assign(editing, emptyForm, row || {})
  if (editing.id) {
    loadDocs(editing.id)
  } else {
    for (const t of docTypes) delete docMap[t]
    if (!editing.code) {
      try {
        const res = await nextReagentCode()
        editing.code = res.code
      } catch { /* 自动生成失败则留空，用户可手填 */ }
    }
  }
  editVisible.value = true
}

const handleSave = async () => {
  await editFormRef.value.validate()
  saving.value = true
  try {
    const payload = { ...editing }
    delete payload.id
    delete payload.manufacturer_name
    delete payload.area_name
    delete payload.stock_quantity
    delete payload.created_at
    delete payload.updated_at
    for (const k in payload) {
      if (payload[k] === null) payload[k] = ''
    }
    if (editing.id) {
      await updateReagent(editing.id, payload)
      ElMessage.success('已更新')
    } else {
      await createReagent(payload)
      ElMessage.success('已新增')
    }
    editVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除试剂「${row.name}」吗？`, '提示', { type: 'warning' })
  await deleteReagent(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(() => {
  loadData()
  loadOptions()
})
</script>

<style scoped>
.form-tip {
  font-size: 12px;
  color: #8a94a6;
  line-height: 1.5;
  margin-top: 4px;
}
</style>
