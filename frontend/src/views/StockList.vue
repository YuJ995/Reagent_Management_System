<template>
  <div>
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #e6f4ff; color: #1677ff"><el-icon :size="26"><Box /></el-icon></div>
          <div>
            <div class="stat-value">{{ overview.reagent_count ?? '-' }}</div>
            <div class="stat-label">试剂品种数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #f6ffed; color: #52c41a"><el-icon :size="26"><Goods /></el-icon></div>
          <div>
            <div class="stat-value">{{ overview.total_quantity ?? '-' }}</div>
            <div class="stat-label">库存总量</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #fff1f0; color: #ff4d4f"><el-icon :size="26"><Warning /></el-icon></div>
          <div>
            <div class="stat-value" style="color:#ff4d4f">{{ overview.alert_count ?? '-' }}</div>
            <div class="stat-label">库存预警</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #f9f0ff; color: #722ed1"><el-icon :size="26"><DataLine /></el-icon></div>
          <div>
            <div class="stat-value">{{ overview.month_in_count ?? '-' }} / {{ overview.month_out_count ?? '-' }}</div>
            <div class="stat-label">本月入库 / 出库笔数</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <div class="page-card">
      <div class="toolbar">
        <h3 style="margin: 0">库存明细</h3>
        <el-switch v-model="onlyAlert" active-text="仅看预警" inactive-text="全部" style="margin-left: 16px" />
        <div class="spacer" />
        <el-button :icon="Refresh" @click="loadData">刷新</el-button>
      </div>
      <el-table :data="filtered" v-loading="loading" stripe border row-key="reagent_id" @row-click="showDetail" class="clickable-table">
        <el-table-column prop="reagent_name" label="试剂名称" min-width="170" show-overflow-tooltip />
        <el-table-column prop="reagent_spec" label="规格" width="120" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="manufacturer_name" label="生产厂家" min-width="160" show-overflow-tooltip />
        <el-table-column prop="storage_env" label="存放环境" width="110" />
        <el-table-column prop="area_name" label="库区" width="90" />
        <el-table-column prop="quantity" label="当前库存" width="110" align="right">
          <template #default="{ row }">
            <span :class="{ 'alert-text': row.alert }">{{ row.quantity }} {{ row.unit }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="min_stock" label="预警下限" width="90" align="right">
          <template #default="{ row }">{{ row.min_stock }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.alert" type="danger" size="small" class="status-alert">库存不足</el-tag>
            <el-tag v-else-if="row.quantity === 0" type="info" size="small">无库存</el-tag>
            <el-tag v-else type="success" size="small">正常</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !list.length" description="暂无库存数据" />
    </div>

    <!-- 库存详情弹窗 -->
    <el-dialog v-model="detailVisible" :title="detailTitle" fullscreen destroy-on-close>
      <template v-if="detailRow">
        <div class="detail-head">
          <el-descriptions :column="4" size="small" border>
            <el-descriptions-item label="试剂名称">{{ detailRow.reagent_name }}</el-descriptions-item>
            <el-descriptions-item label="规格">{{ detailRow.reagent_spec || '-' }}</el-descriptions-item>
            <el-descriptions-item label="分类">{{ detailRow.category || '-' }}</el-descriptions-item>
            <el-descriptions-item label="生产厂家">{{ detailRow.manufacturer_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="存放环境">{{ detailRow.storage_env || '-' }}</el-descriptions-item>
            <el-descriptions-item label="库区">{{ detailRow.area_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="当前库存">
              <span :class="{ 'alert-text': detailRow.alert }">{{ detailRow.quantity }} {{ detailRow.unit }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="预警下限">{{ detailRow.min_stock }} {{ detailRow.unit }}</el-descriptions-item>
          </el-descriptions>
          <div style="margin-top: 10px">
            <el-tag v-if="detailRow.alert" type="danger" size="small">库存不足</el-tag>
            <el-tag v-else-if="detailRow.quantity === 0" type="info" size="small">无库存</el-tag>
            <el-tag v-else type="success" size="small">正常</el-tag>
          </div>
        </div>
        <div class="detail-title">批次明细（{{ detailRow.batches.length }} 个批号）</div>
        <el-table :data="detailRow.batches" size="small" border>
          <el-table-column prop="batch_no" label="批号" min-width="160">
            <template #default="{ row: b }">{{ b.batch_no || '（未填写批号）' }}</template>
          </el-table-column>
          <el-table-column prop="in_time" label="入库时间" width="160">
            <template #default="{ row: b }">{{ b.in_time || '-' }}</template>
          </el-table-column>
          <el-table-column prop="production_date" label="生产日期" width="140">
            <template #default="{ row: b }">{{ b.production_date || '-' }}</template>
          </el-table-column>
          <el-table-column prop="expiry_date" label="有效期至" width="140">
            <template #default="{ row: b }">
              <span :style="b.expiry_date && b.expiry_date < today ? 'color:#f56c6c;font-weight:600' : ''">
                {{ b.expiry_date || '-' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" width="140" align="right">
            <template #default="{ row: b }">{{ b.quantity }} {{ detailRow.unit }}</template>
          </el-table-column>
        </el-table>
      </template>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Box, DataLine, Goods, Refresh, Warning } from '@element-plus/icons-vue'
import { inventoryOverview, listStock } from '../api'

const list = ref([])
const loading = ref(false)
const onlyAlert = ref(false)
const overview = ref({})
const today = new Date().toISOString().slice(0, 10)

const filtered = computed(() => (onlyAlert.value ? list.value.filter((i) => i.alert) : list.value))

// ---- 详情弹窗 ----
const detailVisible = ref(false)
const detailRow = ref(null)
const detailTitle = computed(() => (detailRow.value ? `库存详情 - ${detailRow.value.reagent_name}` : '库存详情'))
const showDetail = (row) => {
  detailRow.value = row
  detailVisible.value = true
}

const loadData = async () => {
  loading.value = true
  try {
    ;[list.value, overview.value] = await Promise.all([listStock(), inventoryOverview()])
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.stat-card {
  background: #fff;
  border-radius: 10px;
  padding: 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.06);
}
.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #1f2d3d;
  line-height: 1.3;
}
.stat-label {
  font-size: 13px;
  color: #8a94a6;
}
.alert-text {
  color: #f56c6c;
  font-weight: 700;
}
.clickable-table :deep(.el-table__row) {
  cursor: pointer;
}
.detail-head {
  margin-bottom: 14px;
}
.detail-title {
  font-size: 13px;
  color: #8a94a6;
  margin-bottom: 8px;
}
</style>
