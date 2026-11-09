<template>
  <div class="page-card">
    <div class="toolbar">
      <div class="page-hint">结论为「合格」的厂家（按厂家取最近一次考核）</div>
      <div class="spacer" />
      <el-button type="primary" :icon="Download" @click="downloadPdf">导出 PDF</el-button>
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border>
      <el-table-column type="index" label="序号" width="70" align="center" />
      <el-table-column prop="supplier_name" label="厂家名称" min-width="200" show-overflow-tooltip>
        <template #default="{ row }"><b>{{ row.supplier_name }}</b></template>
      </el-table-column>
      <el-table-column prop="assessment_no" label="考核编号" width="160" />
      <el-table-column label="考核形式" width="110" align="center">
        <template #default="{ row }">{{ { file_review: '文件审核', site_visit: '现场考察' }[row.assess_form] || row.assess_form }}</template>
      </el-table-column>
      <el-table-column prop="assess_date" label="考核日期" width="110" align="center" />
      <el-table-column prop="total_score" label="总分" width="90" align="right">
        <template #default="{ row }"><b>{{ row.total_score }}</b></template>
      </el-table-column>
      <el-table-column label="等级" width="130" align="center">
        <template #default="{ row }">
          <el-tag type="success" size="small">{{ row.grade }}类</el-tag>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无合格供应商" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Refresh } from '@element-plus/icons-vue'
import { qualifiedPdfUrl, qualifiedSuppliers } from '../api'

const list = ref([])
const loading = ref(false)

const loadData = async () => {
  loading.value = true
  try {
    list.value = await qualifiedSuppliers()
  } finally {
    loading.value = false
  }
}

const downloadPdf = async () => {
  try {
    const resp = await fetch(qualifiedPdfUrl(), {
      headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` },
    })
    if (!resp.ok) {
      const err = await resp.json().catch(() => null)
      ElMessage.error(err?.detail || 'PDF 生成失败')
      return
    }
    const blob = await resp.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = '合格供应商一览表.pdf'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  } catch (e) {
    ElMessage.error('PDF 生成失败')
  }
}

onMounted(loadData)
</script>
