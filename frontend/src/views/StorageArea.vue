<template>
  <div class="page-card">
    <div class="toolbar">
      <h3 style="margin: 0">库区管理</h3>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openEdit()">新增库区</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="name" label="库区名称" min-width="120" />
      <el-table-column prop="code" label="库区编号" width="120" />
      <el-table-column prop="temp_range" label="温度要求" width="140" />
      <el-table-column prop="humidity_range" label="湿度要求" width="140" />
      <el-table-column prop="remark" label="备注" min-width="200" show-overflow-tooltip />
      <el-table-column label="操作" width="180" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; align-items: center; white-space: nowrap">
            <el-button size="small" type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="editVisible" :title="editing.id ? '编辑库区' : '新增库区'" width="480px" destroy-on-close>
      <el-form ref="editFormRef" :model="editing" :rules="editRules" label-width="100px">
        <el-form-item label="库区名称" prop="name">
          <el-input v-model="editing.name" />
        </el-form-item>
        <el-form-item label="库区编号">
          <el-input v-model="editing.code" />
        </el-form-item>
        <el-form-item label="温度要求">
          <el-input v-model="editing.temp_range" />
        </el-form-item>
        <el-form-item label="湿度要求">
          <el-input v-model="editing.humidity_range" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="editing.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Edit, Plus } from '@element-plus/icons-vue'
import { createStorageArea, deleteStorageArea, listStorageAreas, updateStorageArea } from '../api'

const list = ref([])
const loading = ref(false)

const loadData = async () => {
  loading.value = true
  try {
    list.value = await listStorageAreas()
  } finally {
    loading.value = false
  }
}

const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref()
const emptyForm = { id: null, name: '', code: '', temp_range: '', humidity_range: '', remark: '' }
const editing = reactive({ ...emptyForm })
const editRules = { name: [{ required: true, message: '请输入库区名称', trigger: 'blur' }] }

const openEdit = (row) => {
  Object.assign(editing, emptyForm, row || {})
  editVisible.value = true
}

const handleSave = async () => {
  await editFormRef.value.validate()
  saving.value = true
  try {
    const payload = { ...editing }
    delete payload.id
    if (editing.id) {
      await updateStorageArea(editing.id, payload)
      ElMessage.success('已更新')
    } else {
      await createStorageArea(payload)
      ElMessage.success('已新增')
    }
    editVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除库区「${row.name}」吗？`, '提示', { type: 'warning' })
  await deleteStorageArea(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(loadData)
</script>
