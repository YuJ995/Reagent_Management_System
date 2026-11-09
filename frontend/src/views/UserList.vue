<template>
  <div class="page-card">
    <div class="toolbar">
      <span class="tip">共 {{ list.length }} 个用户</span>
      <div class="spacer" />
      <el-button v-if="isAdmin" type="success" :icon="Plus" @click="openEdit()">新增用户</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column prop="username" label="用户名" min-width="140">
        <template #default="{ row }">
          <span style="font-weight: 600">{{ row.username }}</span>
          <el-tag v-if="row.id === currentUserId" size="small" type="warning" style="margin-left: 6px">当前登录</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="real_name" label="姓名" min-width="110">
        <template #default="{ row }">{{ row.real_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="角色" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'" size="small">
            {{ row.role === 'admin' ? '管理员' : '普通用户' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="负责模块" min-width="240">
        <template #default="{ row }">
          <template v-if="row.role === 'admin'">
            <el-tag size="small" type="danger">全部模块</el-tag>
          </template>
          <template v-else-if="row.permissions && row.permissions.length">
            <el-tag v-for="p in row.permissions" :key="p" size="small" style="margin: 1px 4px 1px 0">
              {{ permLabel(p) }}
            </el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" min-width="160">
        <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; align-items: center; white-space: nowrap">
            <el-button size="small" type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button v-if="isAdmin" size="small" type="danger" :icon="Delete" :disabled="row.id === currentUserId" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无用户" />

    <!-- 新增/编辑 -->
    <el-dialog v-model="editVisible" :title="editing.id ? (isAdmin ? '编辑用户' : '修改密码') : '新增用户'" width="460px" destroy-on-close>
      <el-form ref="editFormRef" :model="editing" :rules="editRules" label-width="90px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="editing.username" :disabled="!!editing.id" />
        </el-form-item>
        <template v-if="isAdmin">
          <el-form-item label="姓名">
            <el-input v-model="editing.real_name" />
          </el-form-item>
          <el-form-item label="角色" prop="role">
            <el-select v-model="editing.role" style="width: 100%">
              <el-option label="管理员（可管理用户，拥有全部模块）" value="admin" />
              <el-option label="普通用户" value="user" />
            </el-select>
          </el-form-item>
          <el-form-item label="负责模块">
            <el-select v-model="editing.permissions" multiple filterable collapse-tags
              :disabled="editing.role === 'admin'" placeholder="勾选该员工可负责的模块（留空则仅可访问仪表盘）"
              style="width: 100%">
              <el-option v-for="p in PERMISSIONS" :key="p.key" :label="p.label" :value="p.key" />
            </el-select>
            <div v-if="editing.role === 'admin'" style="font-size: 12px; color: #f56c6c; margin-top: 4px">
              管理员拥有全部模块权限，无需勾选
            </div>
            <div v-else style="font-size: 12px; color: #8a94a6; margin-top: 4px">
              未勾选的模块该员工将看不到菜单、也无操作权限
            </div>
          </el-form-item>
        </template>
        <el-form-item :label="editing.id ? '新密码' : '密码'" :prop="editing.id ? '' : 'password'">
          <el-input
            v-model="editing.password"
            type="password"
            show-password
          />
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
import { createUser, deleteUser, listUsers, updateUser } from '../api'
import { PERMISSIONS, permLabel } from '../constants/permissions'
import { useUserStore } from '../store/user'

const userStore = useUserStore()
const currentUserId = userStore.user?.id
const isAdmin = userStore.user?.role === 'admin'

const list = ref([])
const loading = ref(false)

const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)

const loadData = async () => {
  loading.value = true
  try {
    list.value = await listUsers()
  } finally {
    loading.value = false
  }
}

// ---- 新增/编辑 ----
const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref()
const emptyForm = { id: null, username: '', real_name: '', role: 'user', permissions: [], password: '' }
const editing = reactive({ ...emptyForm })
const editRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  password: [
    { required: true, message: '请输入密码（至少 6 位）', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
}

const openEdit = (row) => {
  Object.assign(editing, emptyForm, row || {})
  editing.password = ''
  editVisible.value = true
}

const handleSave = async () => {
  await editFormRef.value.validate()
  saving.value = true
  try {
    // 普通用户只能修改自己的密码
    const payload = isAdmin
      ? { real_name: editing.real_name, role: editing.role, permissions: editing.permissions, password: editing.password }
      : { password: editing.password }
    if (editing.id) {
      await updateUser(editing.id, payload)
      ElMessage.success('已更新')
    } else {
      await createUser({ username: editing.username, ...payload })
      ElMessage.success('已新增')
    }
    editVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除用户「${row.username}」吗？`, '提示', { type: 'warning' })
  await deleteUser(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(loadData)
</script>
