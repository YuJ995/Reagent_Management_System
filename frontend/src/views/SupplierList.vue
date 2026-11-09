<template>
  <div class="page-card">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        clearable
        style="width: 280px"
        :prefix-icon="Search"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openEdit()">新增厂家</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="name" label="厂家名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="unified_code" label="统一社会信用代码" min-width="180" show-overflow-tooltip />
      <el-table-column prop="license_number" label="经营许可证号" min-width="170" show-overflow-tooltip />
      <el-table-column prop="contact_person" label="联系人" width="100" />
      <el-table-column prop="contact_phone" label="联系电话" width="130" />
      <el-table-column label="操作" width="160" fixed="right" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; align-items: center; white-space: nowrap">
            <el-button size="small" type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无厂家，请先新增" />

    <!-- 新增/编辑 -->
    <el-dialog v-model="editVisible" :title="editing.id ? '编辑厂家' : '新增厂家'" width="720px" destroy-on-close>
      <el-form ref="editFormRef" :model="editing" :rules="editRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="厂家名称" prop="name">
              <el-input v-model="editing.name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系人">
              <el-input v-model="editing.contact_person" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input v-model="editing.contact_phone" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="邮箱">
              <el-input v-model="editing.email" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="地址">
              <el-input v-model="editing.address" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="统一社会信用代码">
              <el-input v-model="editing.unified_code" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生产许可证号">
              <el-input v-model="editing.production_license_number" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="经营许可证号">
              <el-input v-model="editing.license_number" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="备案凭证号">
              <el-input v-model="editing.filing_number" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="质量保证协议号">
              <el-input v-model="editing.agreement_number" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="资质情况说明">
              <el-input v-model="editing.qualification" type="textarea" :rows="3" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="editing.remark" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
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
import { Search, Plus, Edit, Delete } from '@element-plus/icons-vue'
import { createSupplier, deleteSupplier, listSuppliers, updateSupplier } from '../api'

const list = ref([])
const loading = ref(false)
const keyword = ref('')

const loadData = async () => {
  loading.value = true
  try {
    list.value = await listSuppliers({ keyword: keyword.value })
  } finally {
    loading.value = false
  }
}

// ---- 新增/编辑 ----
const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref()
const emptyForm = {
  id: null, name: '', unified_code: '', license_number: '', production_license_number: '',
  filing_number: '', agreement_number: '', contact_person: '',
  contact_phone: '', address: '', email: '', qualification: '', remark: '',
}
const editing = reactive({ ...emptyForm })
const editRules = { name: [{ required: true, message: '请输入厂家名称', trigger: 'blur' }] }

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
    delete payload.created_at
    delete payload.documents
    if (editing.id) {
      await updateSupplier(editing.id, payload)
      ElMessage.success('已更新')
    } else {
      await createSupplier(payload)
      ElMessage.success('已新增')
    }
    editVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除厂家「${row.name}」吗？`, '提示', { type: 'warning' })
  await deleteSupplier(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(loadData)
</script>
