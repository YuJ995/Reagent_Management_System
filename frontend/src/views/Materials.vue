<template>
  <div class="page-card">
    <el-tabs v-model="activeTab">
      <!-- 品种材料 -->
      <el-tab-pane label="品种材料" name="reagent">
        <div class="toolbar">
          <el-select
            v-model="reagentId"
            filterable
            remote
            :remote-method="searchReagent"
            :loading="optLoading"
            style="width: 360px"
            @change="loadReagentDetail"
          >
            <el-option v-for="r in reagents" :key="r.id" :label="`${r.code || ''} ${r.name}（${r.spec || '-'}）`" :value="r.id" />
          </el-select>
          <el-button type="primary" :icon="Search" @click="loadReagentDetail">查看材料</el-button>
          <div class="spacer" />
          <el-button type="primary" plain @click="goReagentEdit">去试剂品种上传/维护材料</el-button>
        </div>

        <el-alert
          type="info"
          :closable="false"
          show-icon
          title="医疗器械品种应归档：说明书、医疗器械注册证、质检报告、外包装图片。材料在「试剂品种 → 编辑」页面中上传，重新上传自动覆盖原文件。"
          style="margin-bottom: 14px"
        />

        <template v-if="reagent">
          <el-descriptions title="试剂品种档案" :column="3" border style="margin-bottom: 16px">
            <el-descriptions-item label="编码">{{ reagent.code || '—' }}</el-descriptions-item>
            <el-descriptions-item label="名称">{{ reagent.name }}</el-descriptions-item>
            <el-descriptions-item label="规格">{{ reagent.spec || '—' }}</el-descriptions-item>
            <el-descriptions-item label="生产厂家">{{ reagent.manufacturer_name || '—' }}</el-descriptions-item>
            <el-descriptions-item label="分类">{{ reagent.category || '—' }}</el-descriptions-item>
            <el-descriptions-item label="医疗器械">
              <el-tag :type="reagent.is_medical ? 'danger' : 'info'" size="small">{{ reagent.is_medical ? '是' : '否' }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="库存">{{ reagent.stock_quantity }} {{ reagent.unit }}</el-descriptions-item>
            <el-descriptions-item label="试剂码">{{ reagent.barcode || '—' }}</el-descriptions-item>
            <el-descriptions-item label="存放环境">{{ reagent.storage_env || '—' }}</el-descriptions-item>
          </el-descriptions>

          <h4 style="margin-bottom: 10px">品种材料（{{ reagentDocs.length }} 份）</h4>
          <el-table :data="reagentDocs" v-loading="reagentDocsLoading" stripe border>
            <el-table-column prop="doc_type" label="类型" width="150">
              <template #default="{ row }">
                <el-tag size="small" :type="reagentDocTypeColor(row.doc_type)">{{ row.doc_type }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="file_name" label="文件名称" min-width="240" show-overflow-tooltip />
            <el-table-column label="大小" width="100">
              <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
            </el-table-column>
            <el-table-column prop="uploaded_at" label="上传时间" width="170">
              <template #default="{ row }">{{ row.uploaded_at?.replace('T', ' ').slice(0, 19) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="90" align="center">
              <template #default="{ row }">
                <el-button size="small" type="primary" link :icon="View" @click="previewReagentDoc(row)">预览</el-button>
              </template>
            </el-table-column>
            <template #empty>
              <el-empty description="该试剂尚未上传材料，请先在「试剂品种 → 编辑」中上传" />
            </template>
          </el-table>
        </template>
        <el-empty v-else description="请先选择试剂查看其材料档案" />
      </el-tab-pane>
    </el-tabs>
  </div>

  <DocPreview ref="previewRef" />
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Search, View } from '@element-plus/icons-vue'
import { getReagent, listReagentDocuments, listReagents, reagentDocumentUrl } from '../api'
import DocPreview from '../components/DocPreview.vue'

const router = useRouter()
const previewRef = ref()
const activeTab = ref('reagent')

// ---- 品种材料 ----
const reagents = ref([])
const optLoading = ref(false)
const reagentId = ref(null)
const reagent = ref(null)
const reagentDocs = ref([])
const reagentDocsLoading = ref(false)

const searchReagent = async (kw = '') => {
  optLoading.value = true
  try {
    reagents.value = await listReagents({ keyword: kw })
  } finally {
    optLoading.value = false
  }
}

const loadReagentDetail = async () => {
  if (!reagentId.value) return
  reagent.value = await getReagent(reagentId.value)
  reagentDocsLoading.value = true
  try {
    reagentDocs.value = await listReagentDocuments(reagentId.value)
  } finally {
    reagentDocsLoading.value = false
  }
}

const previewReagentDoc = (row) => {
  previewRef.value.open({
    url: reagentDocumentUrl(row.id),
    title: `${row.doc_name} - ${row.file_name}`,
    fileName: row.file_name,
  })
}

const goReagentEdit = () => router.push('/reagents')

const reagentDocTypeColor = (t) => {
  const map = { 说明书: 'primary', 医疗器械注册证: 'danger', 质检报告: 'warning', 外包装图片: 'success' }
  return map[t] || 'info'
}

// ---- 通用 ----
const formatSize = (bytes) => {
  if (!bytes) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

onMounted(() => {
  searchReagent()
})
</script>
