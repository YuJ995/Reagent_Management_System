<template>
  <div>
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <el-tooltip placement="top" :show-after="300" effect="light">
          <template #content>
            <div class="tip-list">
              <div class="tip-title">试剂品种明细（共 {{ species.length }} 种）</div>
              <div v-for="r in species" :key="r.id" class="tip-item">{{ r.name }}（{{ r.spec || '-' }}） 库存 {{ r.stock_quantity }} {{ r.unit }}</div>
              <div v-if="!species.length" class="tip-empty">暂无数据</div>
            </div>
          </template>
          <div class="stat-card">
            <div class="stat-icon" style="background: #e6f4ff; color: #1677ff"><el-icon :size="26"><Box /></el-icon></div>
            <div>
              <div class="stat-value">{{ overview.reagent_count ?? '-' }}</div>
              <div class="stat-label">试剂品种数</div>
            </div>
          </div>
        </el-tooltip>
      </el-col>
      <el-col :span="6">
        <el-tooltip placement="top" :show-after="300" effect="light">
          <template #content>
            <div class="tip-list">
              <div class="tip-title">库存明细（共 {{ stockSpecies.length }} 种有库存）</div>
              <div v-for="r in stockSpecies" :key="r.id" class="tip-item">{{ r.name }}（{{ r.spec || '-' }}） 库存 {{ r.stock_quantity }} {{ r.unit }}</div>
              <div v-if="!stockSpecies.length" class="tip-empty">暂无数据</div>
            </div>
          </template>
          <div class="stat-card">
            <div class="stat-icon" style="background: #f6ffed; color: #52c41a"><el-icon :size="26"><Goods /></el-icon></div>
            <div>
              <div class="stat-value">{{ overview.total_quantity ?? '-' }}</div>
              <div class="stat-label">库存总量</div>
            </div>
          </div>
        </el-tooltip>
      </el-col>
      <el-col :span="6">
        <el-tooltip placement="top" :show-after="300" effect="light">
          <template #content>
            <div class="tip-list">
              <div class="tip-title">库存预警明细（{{ alerts.length }} 个）</div>
              <div v-for="(a, i) in alerts" :key="i" class="tip-item">{{ a.name }}（{{ a.spec || '-' }}） 库存 {{ a.quantity }} {{ a.unit }} / 下限 {{ a.min_stock }}</div>
              <div v-if="!alerts.length" class="tip-empty">暂无预警</div>
            </div>
          </template>
          <div class="stat-card">
            <div class="stat-icon" style="background: #fff1f0; color: #ff4d4f"><el-icon :size="26"><Warning /></el-icon></div>
            <div>
              <div class="stat-value" style="color:#ff4d4f">{{ overview.alert_count ?? '-' }}</div>
              <div class="stat-label">库存预警品种</div>
            </div>
          </div>
        </el-tooltip>
      </el-col>
      <el-col :span="6">
        <el-tooltip placement="top" :show-after="300" effect="light">
          <template #content>
            <div class="tip-list">
              <div class="tip-title">本月出入库明细（{{ monthMoves.length }} 笔）</div>
              <div v-for="m in monthMoves" :key="m.id" class="tip-item">
                {{ fmtDate(m.move_time) }} <el-tag :type="m.move_type === 'in' ? 'success' : 'danger'" size="small" style="margin: 0 4px">{{ m.move_type === 'in' ? '入' : '出' }}</el-tag>
                {{ m.reagent_name }} {{ m.quantity }} {{ m.reagent_spec || '' }}
              </div>
              <div v-if="!monthMoves.length" class="tip-empty">本月暂无出入库</div>
            </div>
          </template>
          <div class="stat-card">
            <div class="stat-icon" style="background: #f9f0ff; color: #722ed1"><el-icon :size="26"><DataLine /></el-icon></div>
            <div>
              <div class="stat-value">{{ overview.month_in_count ?? '-' }} / {{ overview.month_out_count ?? '-' }}</div>
              <div class="stat-label">本月入库 / 出库笔数</div>
            </div>
          </div>
        </el-tooltip>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :span="16">
        <div class="page-card">
          <div class="toolbar">
            <h3 style="margin: 0">出入库趋势</h3>
            <el-radio-group v-model="months" size="small" style="margin-left: auto">
              <el-radio-button :value="6">近6月</el-radio-button>
              <el-radio-button :value="12">近12月</el-radio-button>
            </el-radio-group>
          </div>
          <div ref="trendRef" class="chart" />
        </div>
      </el-col>
      <el-col :span="8">
        <div class="page-card">
          <h3 style="margin-bottom: 12px">试剂分类分布</h3>
          <div ref="categoryRef" class="chart" />
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="8">
        <div class="page-card">
          <h3 style="margin-bottom: 12px">库区库存分布</h3>
          <div ref="areaRef" class="chart" />
        </div>
      </el-col>
      <el-col :span="8">
        <div class="page-card">
          <h3 style="margin-bottom: 12px">厂家试剂数量</h3>
          <div ref="manufacturerRef" class="chart" />
        </div>
      </el-col>
      <el-col :span="8">
        <div class="page-card">
          <h3 style="margin-bottom: 12px">预警</h3>
          <el-tabs v-model="alertTab">
            <el-tab-pane :label="`库存预警`" name="stock">
              <el-table :data="alerts" v-loading="alertLoading" size="small" max-height="240" stripe>
                <el-table-column prop="name" label="试剂" min-width="130" show-overflow-tooltip />
                <el-table-column prop="quantity" label="库存" width="80" align="right">
                  <template #default="{ row }">
                    <span style="color:#f56c6c;font-weight:600">{{ row.quantity }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="min_stock" label="下限" width="70" align="right" />
              </el-table>
              <el-empty v-if="!alertLoading && !alerts.length" description="暂无预警" :image-size="60" />
            </el-tab-pane>
            <el-tab-pane label="有效期预警" name="expiry">
              <el-table :data="expiryAlerts" v-loading="expiryAlertLoading" size="small" max-height="240" stripe>
                <el-table-column label="试剂" min-width="130" show-overflow-tooltip>
                  <template #default="{ row }">
                    {{ row.reagent_name }} <span style="color:#8a94a6">({{ row.reagent_spec || '-' }})</span>
                  </template>
                </el-table-column>
                <el-table-column prop="batch_no" label="批号" width="100" show-overflow-tooltip />
                <el-table-column label="有效期至" width="100">
                  <template #default="{ row }">{{ row.expiry_date || '-' }}</template>
                </el-table-column>
                <el-table-column label="剩余天数" width="90" align="right">
                  <template #default="{ row }">
                    <span v-if="row.remaining_days < 0" style="color:#f56c6c;font-weight:600">已过期 {{ -row.remaining_days }} 天</span>
                    <span v-else-if="row.remaining_days <= 30" style="color:#faad14;font-weight:600">{{ row.remaining_days }} 天</span>
                    <span v-else style="color:#1677ff">{{ row.remaining_days }} 天</span>
                  </template>
                </el-table-column>
                <el-table-column prop="quantity" label="库存" width="70" align="right" />
              </el-table>
              <el-empty v-if="!expiryAlertLoading && !expiryAlerts.length" description="暂无预警" :image-size="60" />
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { Box, DataLine, Goods, Warning } from '@element-plus/icons-vue'
import { areaDist, categoryDist, expiryAlert, inventoryOverview, listMovements, listReagents, manufacturerDist, movementTrend, stockAlert } from '../api'

const overview = ref({})
const months = ref(6)
const alerts = ref([])
const alertLoading = ref(false)
const alertTab = ref('stock')
const expiryAlerts = ref([])
const expiryAlertLoading = ref(false)
const species = ref([])
const monthMoves = ref([])

const stockSpecies = computed(() => species.value.filter((s) => s.stock_quantity > 0))

const fmtDate = (iso) => {
  if (!iso) return ''
  const d = new Date(iso)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const trendRef = ref()
const categoryRef = ref()
const areaRef = ref()
const manufacturerRef = ref()
const charts = []

const renderTrend = async () => {
  const data = await movementTrend(months.value)
  const chart = echarts.init(trendRef.value)
  chart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const arr = [`<b>${params[0]?.axisValue ?? ''}</b>`]
        params.forEach((p) => arr.push(`${p.marker}${p.seriesName}：${p.value}`))
        return arr.join('<br/>')
      },
    },
    legend: { data: ['入库', '出库'], top: 0 },
    grid: { left: 40, right: 20, top: 36, bottom: 24 },
    xAxis: { type: 'category', data: data.months },
    yAxis: { type: 'value', name: '数量' },
    series: [
      { name: '入库', type: 'bar', data: data.in, itemStyle: { color: '#52c41a' }, barMaxWidth: 28 },
      { name: '出库', type: 'bar', data: data.out, itemStyle: { color: '#ff4d4f' }, barMaxWidth: 28 },
    ],
  })
  charts.push(chart)
}

const renderPie = (el, data, color) => {
  const chart = echarts.init(el)
  chart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: (p) => `${p.marker}${p.name}<br/>数量：${p.value}<br/>占比：${p.percent}%`,
    },
    legend: { orient: 'vertical', right: 0, top: 'middle', textStyle: { fontSize: 12 } },
    series: [
      {
        type: 'pie',
        radius: ['38%', '68%'],
        center: ['40%', '50%'],
        data,
        label: { show: false },
        color,
      },
    ],
  })
  charts.push(chart)
}

const renderAll = async () => {
  const [cate, area, manu, alertData, expData] = await Promise.all([
    categoryDist(),
    areaDist(),
    manufacturerDist(),
    stockAlert(),
    expiryAlert(),
  ])
  alerts.value = alertData
  expiryAlerts.value = expData
  renderPie(categoryRef.value, cate, ['#1677ff', '#52c41a', '#faad14', '#722ed1', '#13c2c2', '#eb2f96'])
  renderPie(areaRef.value, area, ['#1677ff', '#13c2c2', '#faad14', '#722ed1', '#52c41a'])
  // 厂家分布条形图
  const chart = echarts.init(manufacturerRef.value)
  chart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => `${params[0]?.axisValue ?? ''}<br/>${params[0]?.marker ?? ''}试剂数量：${params[0]?.value ?? 0} 种`,
    },
    grid: { left: 110, right: 20, top: 10, bottom: 24 },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: { type: 'category', data: manu.map((i) => i.name), inverse: true },
    series: [{ type: 'bar', data: manu.map((i) => i.value), itemStyle: { color: '#1677ff' }, barMaxWidth: 18 }],
  })
  charts.push(chart)
}

watch(months, renderTrend)

const handleResize = () => charts.forEach((c) => c.resize())

onMounted(async () => {
  const now = new Date()
  const monthStart = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-01`
  const [ov, sp, mm] = await Promise.all([
    inventoryOverview(),
    listReagents(),
    listMovements({ start: monthStart }),
  ])
  overview.value = ov
  species.value = sp
  monthMoves.value = mm
  renderTrend()
  renderAll()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  charts.forEach((c) => c.dispose())
})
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
.chart {
  height: 300px;
}
.tip-list {
  max-width: 320px;
  max-height: 280px;
  overflow-y: auto;
  font-size: 12px;
  line-height: 1.9;
}
.tip-title {
  font-weight: 600;
  color: #1f2d3d;
  border-bottom: 1px solid #eee;
  margin-bottom: 4px;
  padding-bottom: 2px;
}
.tip-item {
  white-space: nowrap;
  color: #4a5568;
}
.tip-empty {
  color: #a0a6b3;
}
</style>
