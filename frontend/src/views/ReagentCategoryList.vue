<template>
  <div class="page-card">
    <div class="toolbar">
      <h3 style="margin: 0">试剂分类</h3>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openEdit()">新增分类</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="sort_order" label="排序" width="70" align="center" />
      <el-table-column prop="name" label="分类名称" min-width="140" />
      <el-table-column prop="remark" label="备注" min-width="220" show-overflow-tooltip />
      <el-table-column label="操作" width="180" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; align-items: center; white-space: nowrap">
            <el-button size="small" type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="editVisible" :title="editing.id ? '编辑分类' : '新增分类'" width="480px" destroy-on-close>
      <el-form ref="editFormRef" :model="editing" :rules="editRules" label-width="90px">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="editing.name" />
        </el-form-item>
        <el-form-item label="排序号">
          <el-input-number v-model="editing.sort_order" :min="0" :step="1" style="width: 100%" />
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
import { createReagentCategory, deleteReagentCategory, listReagentCategories, updateReagentCategory } from '../api'

const list = ref([])
const loading = ref(false)

const loadData = async () => {
  loading.value = true
  try {
    list.value = await listReagentCategories()
  } finally {
    loading.value = false
  }
}

const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref()
const emptyForm = { id: null, name: '', sort_order: 0, remark: '' }
const editing = reactive({ ...emptyForm })
const editRules = { name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }] }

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
      await updateReagentCategory(editing.id, payload)
      ElMessage.success('已更新')
    } else {
      await createReagentCategory(payload)
      ElMessage.success('已新增')
    }
    editVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除分类「${row.name}」吗？`, '提示', { type: 'warning' })
  await deleteReagentCategory(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(loadData)
</script>
