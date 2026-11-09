<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="filters.supplier_id" placeholder="按厂家筛选" clearable style="width: 220px" @change="loadData">
        <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
      <el-select v-model="filters.grade" placeholder="按等级筛选" clearable style="width: 140px" @change="loadData">
        <el-option label="A类（≥80）" value="A" />
        <el-option label="B类（60-79）" value="B" />
        <el-option label="C类（<60）" value="C" />
      </el-select>
      <el-select v-model="filters.conclusion" placeholder="按结论筛选" clearable style="width: 150px" @change="loadData">
        <el-option label="合格" value="qualified" />
        <el-option label="需进一步评估" value="reevaluate" />
        <el-option label="不合格" value="unqualified" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="考核编号/厂家" clearable style="width: 200px" :prefix-icon="Search" @keyup.enter="loadData" @clear="loadData" />
      <el-button type="primary" :icon="Search" @click="loadData">查询</el-button>
      <div class="spacer" />
      <el-button type="success" :icon="Plus" @click="openCreate">新建考核</el-button>
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-table :data="list" v-loading="loading" stripe border row-key="id" @row-click="openDetail">
      <el-table-column prop="assessment_no" label="考核编号" width="160">
        <template #default="{ row }"><span style="font-weight: 600">{{ row.assessment_no }}</span></template>
      </el-table-column>
      <el-table-column prop="supplier_name" label="厂家" min-width="170" show-overflow-tooltip />
      <el-table-column label="考核形式" width="110" align="center">
        <template #default="{ row }">{{ { file_review: '文件审核', site_visit: '现场考察' }[row.assess_form] || row.assess_form }}</template>
      </el-table-column>
      <el-table-column prop="assess_date" label="考核日期" width="110" align="center">
        <template #default="{ row }">{{ row.assess_date || '-' }}</template>
      </el-table-column>
      <el-table-column prop="contact_person" label="联系人" width="100" align="center" />
      <el-table-column prop="total_score" label="总分" width="90" align="right">
        <template #default="{ row }"><b>{{ row.total_score }}</b></template>
      </el-table-column>
      <el-table-column label="等级" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="row.grade === 'A' ? 'success' : row.grade === 'B' ? 'warning' : 'danger'" size="small">
            {{ row.grade }}类
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="结论" min-width="130" show-overflow-tooltip>
        <template #default="{ row }">{{ conclusionText(row.conclusion) }}</template>
      </el-table-column>
      <el-table-column label="附件" width="90" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.files?.length" type="primary" size="small">{{ row.files.length }}</el-tag>
          <span v-else style="color:#bbb">—</span>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="150">
        <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="260" align="center">
        <template #default="{ row }">
          <div style="display: flex; gap: 6px; justify-content: center; white-space: nowrap">
            <el-button size="small" type="primary" @click.stop="openDetail(row)">详情</el-button>
            <el-button size="small" type="success" @click.stop="downloadPdf(row)">PDF</el-button>
            <el-button size="small" type="warning" @click.stop="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click.stop="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !list.length" description="暂无考核记录" />

    <!-- 新建/编辑考核 -->
    <el-dialog v-model="formVisible" :title="editingId ? '编辑考核' : '新建考核'" fullscreen destroy-on-close>
      <el-form :model="form" label-width="90px">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="厂家" required>
              <el-select v-model="form.supplier_id" filterable placeholder="选择厂家" style="width: 100%" @change="onSupplierChange">
                <el-option v-for="s in suppliers" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="考核形式">
              <el-select v-model="form.assess_form" style="width: 100%">
                <el-option label="文件审核" value="file_review" />
                <el-option label="现场考察" value="site_visit" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="考核日期">
              <el-date-picker v-model="form.assess_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="公司性质">
              <el-select v-model="form.company_type" clearable placeholder="选择公司性质" style="width: 100%">
                <el-option label="国有独资" value="国有独资" />
                <el-option label="外商独资" value="外商独资" />
                <el-option label="民营" value="民营" />
                <el-option label="个体工商户" value="个体工商户" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系人">
              <el-input v-model="form.contact_person" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="移动电话">
              <el-input v-model="form.contact_phone" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="固定电话">
              <el-input v-model="form.fixed_phone" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="地址">
              <el-input v-model="form.address" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="经营范围">
              <el-input v-model="form.business_scope" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">考核内容（{{ totalScore }} / 100 分）</el-divider>
        <el-table :data="displayedItems" size="small" border>
          <el-table-column label="序号" width="55" align="center">
            <template #default="{ row }">{{ row.item_no }}</template>
          </el-table-column>
          <el-table-column label="分类" width="110" align="center">
            <template #default="{ row }">{{ catText(row) }}</template>
          </el-table-column>
          <el-table-column label="考核内容" min-width="250" show-overflow-tooltip>
            <template #default="{ row }">{{ itemName(row) }}</template>
          </el-table-column>
          <el-table-column label="内容说明" min-width="240" show-overflow-tooltip>
            <template #default="{ row }">{{ itemDetail(row) }}</template>
          </el-table-column>
          <el-table-column label="分值" width="70" align="center">
            <template #default="{ row }">{{ row.item_no === 1 ? 50 : (row.max_score || '/') }}</template>
          </el-table-column>
          <el-table-column label="得分" width="130" align="center">
            <template #default="{ row }">
              <el-input-number v-if="row.item_no === 1 || row.max_score" v-model="row.score" :min="0" :max="row.item_no === 1 ? 50 : row.max_score" :step="1" size="small" controls-position="right" style="width: 100%" @change="calcTotal" />
              <span v-else style="color:#bbb">/</span>
            </template>
          </el-table-column>
          <el-table-column label="备注/记录" min-width="300">
            <template #default="{ row }">
              <template v-if="row.item_no === 1">
                <div class="cert-panel">
                  <div class="cert-title" v-if="certUploaded.length">
                    厂家已上传：{{ certUploaded.join('、') }}
                  </div>
                  <div v-for="c in CERT_LIST" :key="c" class="cert-row">
                    <el-checkbox :model-value="certChecked.includes(c)" @change="(v) => toggleCert(c, v)" size="small" class="cert-check">
                      {{ c }}
                    </el-checkbox>
                    <span v-if="certChecked.includes(c)" class="cert-ops">
                      <el-button v-if="certFiles[c]" size="small" link type="primary" @click="previewCert(c)">预览</el-button>
                      <el-button v-if="certFiles[c]" size="small" link type="danger" @click="removeCert(c)">删除</el-button>
                      <el-upload :show-file-list="false" accept=".pdf" :before-upload="(f) => uploadCert(f, c)">
                        <el-button size="small" link type="success">
                          {{ certFiles[c] ? '重新上传' : '上传PDF' }}
                        </el-button>
                      </el-upload>
                      <el-tag v-if="certFiles[c]" size="small" type="info">{{ certFiles[c].file_name }}</el-tag>
                    </span>
                    <el-input v-if="c === '其他'" v-model="otherText" size="small" placeholder="补充说明" clearable style="width: 240px; margin-left: 8px" @input="syncCertRemark" />
                  </div>
                  </div>
                </template>
              <el-input v-else v-model="row.remark" size="small" placeholder="备注记录" />
            </template>
          </el-table-column>
        </el-table>

        <el-row :gutter="12" style="margin-top: 14px">
          <el-col :span="24">
            <el-form-item label="结论">
              <div style="display: flex; flex-direction: column; gap: 4px; width: 100%">
                <el-checkbox :model-value="form.conclusion === 'qualified'" @change="(v) => (form.conclusion = v ? 'qualified' : '')">合格，列入合格供应商或持续合作。</el-checkbox>
                <el-checkbox :model-value="form.conclusion === 'reevaluate'" @change="(v) => (form.conclusion = v ? 'reevaluate' : '')">需进一步评估，暂不列入合格供应商。</el-checkbox>
                <el-checkbox :model-value="form.conclusion === 'unqualified'" @change="(v) => (form.conclusion = v ? 'unqualified' : '')">不合格，不列入合格供应商。</el-checkbox>
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="评价综合意见">
              <el-input v-model="form.assessment_opinion" type="textarea" :rows="3" placeholder="评价综合意见" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="评价人签字">
              <el-input v-model="form.evaluator" placeholder="评价人签字" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="评价日期">
              <el-date-picker v-model="form.evaluator_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="审批意见">
              <el-input v-model="form.approval_opinion" type="textarea" :rows="3" placeholder="审批意见" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="质量负责人签字">
              <el-input v-model="form.approver" placeholder="质量负责人签字" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="审批日期">
              <el-date-picker v-model="form.approver_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="form.remark" placeholder="备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <!-- 详情 -->
    <el-dialog v-model="detailVisible" :title="`考核详情 - ${detailRow?.assessment_no || ''}`" fullscreen destroy-on-close>
      <template v-if="detailRow">
        <el-descriptions :column="4" size="small" border style="margin-bottom: 14px">
          <el-descriptions-item label="考核编号">{{ detailRow.assessment_no }}</el-descriptions-item>
          <el-descriptions-item label="厂家">{{ detailRow.supplier_name }}</el-descriptions-item>
          <el-descriptions-item label="考核形式">{{ { file_review: '文件审核', site_visit: '现场考察' }[detailRow.assess_form] }}</el-descriptions-item>
          <el-descriptions-item label="考核日期">{{ detailRow.assess_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系人">{{ detailRow.contact_person }}</el-descriptions-item>
          <el-descriptions-item label="移动电话">{{ detailRow.contact_phone }}</el-descriptions-item>
          <el-descriptions-item label="固定电话">{{ detailRow.fixed_phone }}</el-descriptions-item>
          <el-descriptions-item label="公司性质">{{ detailRow.company_type }}</el-descriptions-item>
          <el-descriptions-item label="地址" :span="2">{{ detailRow.address }}</el-descriptions-item>
          <el-descriptions-item label="经营范围" :span="2">{{ detailRow.business_scope }}</el-descriptions-item>
        </el-descriptions>
        <div class="detail-title">考核内容（总分 {{ detailRow.total_score }} / 100）</div>
        <el-table :data="detailItems" size="small" border>
          <el-table-column label="序号" width="55" align="center">
            <template #default="{ row }">{{ row.item_no }}</template>
          </el-table-column>
          <el-table-column label="分类" width="110" align="center">
            <template #default="{ row }">{{ catText(row) }}</template>
          </el-table-column>
          <el-table-column label="考核内容" min-width="250" show-overflow-tooltip>
            <template #default="{ row }">{{ itemName(row) }}</template>
          </el-table-column>
          <el-table-column label="内容说明" min-width="240" show-overflow-tooltip>
            <template #default="{ row }">{{ itemDetail(row) }}</template>
          </el-table-column>
          <el-table-column label="分值" width="70" align="center">
            <template #default="{ row }">{{ row.item_no === 1 ? 50 : (row.max_score || '/') }}</template>
          </el-table-column>
          <el-table-column label="得分" width="80" align="center">
            <template #default="{ row }"><b :style="{ color: row.score > 0 ? '#1890ff' : '#999' }">{{ row.item_no === 1 ? row.score : (row.max_score ? row.score : '/') }}</b></template>
          </el-table-column>
          <el-table-column prop="remark" label="备注/记录" min-width="180" show-overflow-tooltip />
        </el-table>
        <div class="detail-title" style="margin-top: 12px">资质附件（{{ detailRow.files?.length || 0 }} 份）</div>
        <div v-if="detailRow.files?.length" class="file-list">
          <div v-for="f in detailRow.files" :key="f.id" class="file-item">
            <el-tag size="small" type="primary">{{ f.cert_name || '已上传附件' }}</el-tag>
            <span class="file-name">{{ f.file_name }}</span>
            <el-button size="small" link type="primary" @click="previewCertFile(f)">预览</el-button>
          </div>
        </div>
        <div v-else class="file-empty">暂无资质附件</div>
        <el-descriptions :column="2" size="small" border style="margin-top: 14px">
          <el-descriptions-item label="等级">
            <el-tag :type="detailRow.grade === 'A' ? 'success' : detailRow.grade === 'B' ? 'warning' : 'danger'" size="small">{{ detailRow.grade }}类</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="结论">{{ conclusionText(detailRow.conclusion) }}</el-descriptions-item>
          <el-descriptions-item label="评价综合意见" :span="2">{{ detailRow.assessment_opinion || '-' }}</el-descriptions-item>
          <el-descriptions-item label="评价人签字">{{ detailRow.evaluator || '-' }}</el-descriptions-item>
          <el-descriptions-item label="评价日期">{{ detailRow.evaluator_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="审批意见">{{ detailRow.approval_opinion || '-' }}</el-descriptions-item>
          <el-descriptions-item label="审批日期">{{ detailRow.approver_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="质量负责人签字" :span="2">{{ detailRow.approver || '-' }}</el-descriptions-item>
        </el-descriptions>
      </template>
      <template #footer>
        <el-button type="success" @click="detailPdf">生成 PDF</el-button>
        <el-button type="primary" @click="detailPreviewPdf">预览 PDF</el-button>
        <el-button type="warning" @click="detailEdit">编辑</el-button>
        <el-button type="danger" @click="detailDelete">删除</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import {
  assessmentFileUrl, createAssessment, deleteAssessment, deleteAssessmentFile,
  listAssessments, listDocuments, listSuppliers, updateAssessment,
  uploadAssessmentFile,
} from '../api'

// 与后端模板一致的证件清单（12 项）
const CERT_LIST = [
  '营业执照复印件',
  '开户许可证复印件（如果有，请提供）',
  '法人身份证复印件',
  '法人的公司授权证明原件或复印件',
  '联系人身份证复印件',
  '联系人的公司授权证明原件或复印件',
  '品牌代理证明复印件（如果有，请提供）',
  '授权经营证书复印件（如果有，请提供）',
  '资质证书复印件（如ISO等）（如果有，请提供）',
  '关联公司证明原件或复印件（如果有，请提供）',
  '安全生产标准化证书复印件（如果有，请提供）',
  '其他',
]

// 厂家资质自动勾选（按 doc_type 模糊匹配）
const matchCerts = (docType) => {
  const t = docType || ''
  const map = [
    ['营业执照', '营业执照复印件'],
    ['开户', '开户许可证复印件（如果有，请提供）'],
    ['法人', '法人身份证复印件'],
    ['授权', '法人的公司授权证明原件或复印件'],
    ['联系人', '联系人身份证复印件'],
    ['品牌', '品牌代理证明复印件（如果有，请提供）'],
    ['经营', '授权经营证书复印件（如果有，请提供）'],
    ['ISO', '资质证书复印件（如ISO等）（如果有）'],
    ['关联', '关联公司证明原件或复印件（如果有）'],
    ['安全', '安全生产标准化证书复印件（如果有）'],
  ]
  for (const [kw, cert] of map) {
    if (t.includes(kw)) return cert
  }
  return ''
}

// 与后端 ITEM_TEMPLATE 一致（按 20260815_130511.html）：通用内容50 + 文件审核50 / 现场考察50，二选一，满分100
const ITEM_TEMPLATE = [
  { item_no: 1, category: '通用内容（必填）', item_name: '1、证件齐全情况', max_score: 50, score: 0, remark: '' },
  { item_no: 2, category: '文件审核内容', item_name: '2、营业额、资金实力', max_score: 30, score: 0, remark: '' },
  { item_no: 3, category: '文件审核内容', item_name: '3、价格竞争力、支付方式', max_score: 10, score: 0, remark: '' },
  { item_no: 4, category: '文件审核内容', item_name: '4、售后服务到位', max_score: 10, score: 0, remark: '' },
  { item_no: 5, category: '现场考察内容', item_name: '5、质量管理体系健全', max_score: 10, score: 0, remark: '' },
  { item_no: 6, category: '现场考察内容', item_name: '6、安全管理体系健全', max_score: 5, score: 0, remark: '' },
  { item_no: 7, category: '现场考察内容', item_name: '7、厂区和办公区的整洁有序性', max_score: 5, score: 0, remark: '' },
  { item_no: 8, category: '现场考察内容', item_name: '8、人员管理情况，配备足够的人员', max_score: 5, score: 0, remark: '' },
  { item_no: 9, category: '现场考察内容', item_name: '9、业务管理流程清晰', max_score: 5, score: 0, remark: '' },
  { item_no: 10, category: '现场考察内容', item_name: '10、物料管理规范情况', max_score: 5, score: 0, remark: '' },
  { item_no: 11, category: '现场考察内容', item_name: '11、设备配备情况', max_score: 5, score: 0, remark: '' },
  { item_no: 12, category: '现场考察内容', item_name: '12、生产能力满足采购需求情况', max_score: 5, score: 0, remark: '' },
  { item_no: 13, category: '现场考察内容', item_name: '13、生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书', max_score: 5, score: 0, remark: '' },
]

// 与 PDF 一致的条目展示文案（按 20260815_130511.html）：序号 -> { 名称, 内容说明 }
const ITEM_TEXT = {
  1: { name: '1、证件齐全情况', detail: '' },
  2: { name: '2、营业额、资金实力', detail: '供应商最近三年的营业额情况，财务状况稳定。' },
  3: { name: '3、价格竞争力、支付方式', detail: '行业内价格水平、支付方式符合公司要求情况。' },
  4: { name: '4、售后服务到位', detail: '售后服务到位。' },
  5: { name: '5、质量管理体系健全', detail: '质量管理体系健全。' },
  6: { name: '6、安全管理体系健全', detail: '安全管理体系健全。' },
  7: { name: '7、厂区和办公区的整洁有序性', detail: '厂区和办公区的整洁有序性。' },
  8: { name: '8、人员管理情况，配备足够的人员', detail: '人员管理情况，配备足够的人员。' },
  9: { name: '9、业务管理流程清晰', detail: '业务管理流程清晰。' },
  10: { name: '10、物料管理规范情况', detail: '物料管理规范情况。' },
  11: { name: '11、设备配备情况', detail: '设备配备情况。' },
  12: { name: '12、生产能力满足采购需求情况', detail: '生产能力满足采购需求情况。' },
  13: { name: '13、生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书', detail: '生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书。' },
}
// 展示用（兼容旧记录）：名称/内容说明按 HTML 文案，分类 '通用内容' -> '通用内容（必填）'
const itemName = (row) => ITEM_TEXT[row.item_no]?.name || row.item_name
const itemDetail = (row) => ITEM_TEXT[row.item_no]?.detail || ''
const catText = (row) => (row.category === '通用内容' ? '通用内容（必填）' : row.category) || ''

const list = ref([])
const suppliers = ref([])
const loading = ref(false)
const saving = ref(false)
const filters = reactive({ supplier_id: '', grade: '', conclusion: '', keyword: '' })

const fmtTime = (t) => (t || '').replace('T', ' ').slice(0, 19)
const conclusionText = (c) => ({
  qualified: '合格，列入合格供应商或持续合作。',
  reevaluate: '需进一步评估，暂不列入合格供应商。',
  unqualified: '不合格，不列入合格供应商。',
}[c] || c || '-')

const loadSuppliers = async () => {
  suppliers.value = await listSuppliers({})
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {}
    if (filters.supplier_id) params.supplier_id = filters.supplier_id
    if (filters.grade) params.grade = filters.grade
    if (filters.conclusion) params.conclusion = filters.conclusion
    if (filters.keyword) params.keyword = filters.keyword
    list.value = await listAssessments(params)
  } finally {
    loading.value = false
  }
}

// ---- 表单 ----
const formVisible = ref(false)
const editingId = ref(0)
const emptyForm = () => ({
  supplier_id: '', assess_form: 'file_review', assess_date: '',
  conclusion: '',
  contact_person: '', contact_phone: '', fixed_phone: '', address: '',
  company_type: '', business_scope: '', assessment_opinion: '', evaluator: '',
  evaluator_date: '', approval_opinion: '', approver: '', approver_date: '',
  remark: '',
  items: ITEM_TEMPLATE.map((it) => ({ ...it })),
})
const form = reactive(emptyForm())

// 评分模式：通用内容（必填）必选，文件审核 / 现场考察 二选一，各自满分 100
const FILE_REVIEW_NO = [1, 2, 3, 4]
const SITE_VISIT_NO = [1, 5, 6, 7, 8, 9, 10, 11, 12, 13]
const groupNos = (assessForm) => (assessForm === 'file_review' ? FILE_REVIEW_NO : SITE_VISIT_NO)

const totalScore = computed(() => {
  const g = groupNos(form.assess_form)
  return form.items.reduce((s, it) => s + (g.includes(it.item_no) ? Number(it.score) || 0 : 0), 0)
})
// 编辑表格只显示当前考核形式对应的评分组
const displayedItems = computed(() => form.items.filter((it) => groupNos(form.assess_form).includes(it.item_no)))
// 详情表格同样按考核形式过滤
const detailItems = computed(() => (detailRow.value?.items || []).filter((it) => groupNos(detailRow.value.assess_form).includes(it.item_no)))
const calcTotal = () => { /* computed 自动更新 */ }

const certChecked = ref([])
const certUploaded = ref([])
const certFiles = ref({}) // cert_name -> { id, file_name }
const otherText = ref('') // 「其他」补充说明

const onSupplierChange = async (sid) => {
  const s = suppliers.value.find((x) => x.id === sid)
  if (!s) return
  if (!form.contact_person) form.contact_person = s.contact_person || ''
  if (!form.contact_phone) form.contact_phone = s.contact_phone || ''
  if (!form.address) form.address = s.address || ''
  await loadSupplierDocs(sid)
}

const loadSupplierDocs = async (sid) => {
  certUploaded.value = []
  certChecked.value = []
  syncCertRemark()
  if (!sid) return
  try {
    const docs = await listDocuments(sid)
    const matched = new Set()
    for (const d of docs) {
      const cert = matchCerts(d.doc_type)
      if (cert) matched.add(cert)
    }
    certUploaded.value = [...matched]
    certChecked.value = [...matched]
    syncCertRemark()
  } catch (e) {
    /* 忽略 */
  }
}

const syncCertRemark = () => {
  const item1 = form.items.find((it) => it.item_no === 1)
  if (!item1) return
  const parts = certChecked.value.filter((x) => x !== '其他')
  if (certChecked.value.includes('其他')) {
    parts.push(otherText.value ? `其他：${otherText.value}` : '其他')
  }
  item1.remark = parts.join('；')
}

const toggleCert = (cert, checked) => {
  if (checked) {
    if (!certChecked.value.includes(cert)) certChecked.value.push(cert)
  } else {
    certChecked.value = certChecked.value.filter((x) => x !== cert)
    // 取消勾选时删除对应附件记录
    if (certFiles.value[cert]) {
      deleteAssessmentFile(certFiles.value[cert].id).catch(() => {})
      delete certFiles.value[cert]
    }
  }
  syncCertRemark()
}

// 每项证件单独上传 PDF
const uploadCert = async (file, cert) => {
  if (!editingId.value) {
    ElMessage.warning('请先保存考核记录，再上传资质文件')
    return false
  }
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    ElMessage.warning('仅支持 PDF 文件')
    return false
  }
  const formData = new FormData()
  formData.append('file', file)
  formData.append('cert_name', cert)
  try {
    const resp = await uploadAssessmentFile(editingId.value, formData)
    certFiles.value = { ...certFiles.value, [cert]: { id: resp.file_id, file_name: resp.file_name || file.name } }
    ElMessage.success(`「${cert}」上传成功`)
  } catch (e) {
    ElMessage.error('上传失败')
  }
  return false
}

const previewCert = (cert) => {
  const f = certFiles.value[cert]
  if (f?.id) previewCertFile(f)
}

const previewCertFile = async (f) => {
  try {
    const resp = await fetch(assessmentFileUrl(f.id), {
      headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` },
    })
    if (!resp.ok) return ElMessage.error('附件不存在')
    const blob = await resp.blob()
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
  } catch (e) {
    ElMessage.error('预览失败')
  }
}

const removeCert = async (cert) => {
  const f = certFiles.value[cert]
  if (!f) return
  if (!String(f.id).startsWith('tmp')) {
    try {
      await deleteAssessmentFile(f.id)
    } catch (e) { /* 忽略 */ }
  }
  const next = { ...certFiles.value }
  delete next[cert]
  certFiles.value = next
  ElMessage.success('已删除')
}

const openCreate = () => {
  editingId.value = 0
  Object.assign(form, emptyForm())
  certChecked.value = []
  certUploaded.value = []
  certFiles.value = {}
  otherText.value = ''
  formVisible.value = true
}

const openEdit = async (row) => {
  editingId.value = row.id
  Object.assign(form, {
    supplier_id: row.supplier_id, assess_form: row.assess_form, assess_date: row.assess_date,
    conclusion: row.conclusion,
    contact_person: row.contact_person, contact_phone: row.contact_phone,
    fixed_phone: row.fixed_phone, address: row.address, company_type: row.company_type,
    business_scope: row.business_scope, assessment_opinion: row.assessment_opinion,
    evaluator: row.evaluator, evaluator_date: row.evaluator_date,
    approval_opinion: row.approval_opinion, approver: row.approver, approver_date: row.approver_date,
    remark: row.remark,
    items: ITEM_TEMPLATE.map((t) => {
      const exist = (row.items || []).find((x) => x.item_no === t.item_no)
      return { ...t, score: exist ? exist.score : 0, remark: exist ? exist.remark : '' }
    }),
  })
  certUploaded.value = []
  certChecked.value = []
  certFiles.value = {}
  formVisible.value = true
  // 先加载厂家文档（内部会按文档勾选），再合并考核已上传附件与历史勾选
  await loadSupplierDocs(row.supplier_id)
  // 合并考核已上传附件（旧数据 cert_name 可能为空，归入「其他」）
  for (const f of row.files || []) {
    const key = f.cert_name && CERT_LIST.includes(f.cert_name) ? f.cert_name : '其他'
    certFiles.value = { ...certFiles.value, [key]: { id: f.id, file_name: f.file_name } }
    if (!certUploaded.value.includes(key)) certUploaded.value.push(key)
    if (key === '其他' && !certChecked.value.includes('其他')) certChecked.value.push('其他')
  }
  // 合并历史已勾选证件（兼容「其他：补充说明」格式）
  const item1 = (row.items || []).find((x) => x.item_no === 1)
  otherText.value = ''
  if (item1 && item1.remark) {
    const prev = item1.remark.split(/[；;、]/).map((x) => x.trim()).filter(Boolean)
    for (const p of prev) {
      if (p.startsWith('其他：')) {
        otherText.value = p.slice(3).trim()
        if (!certChecked.value.includes('其他')) certChecked.value.push('其他')
      } else if (p === '其他') {
        if (!certChecked.value.includes('其他')) certChecked.value.push('其他')
      } else if (CERT_LIST.includes(p) && !certChecked.value.includes(p)) {
        certChecked.value.push(p)
      }
    }
  }
  syncCertRemark()
}

const handleSave = async () => {
  if (!form.supplier_id) return ElMessage.warning('请选择厂家')
  syncCertRemark()
  saving.value = true
  try {
    const payload = { ...form }
    let saved
    if (editingId.value) {
      saved = await updateAssessment(editingId.value, payload)
      ElMessage.success('考核记录已更新')
    } else {
      saved = await createAssessment(payload)
      ElMessage.success('考核记录已创建，可在证件项继续上传资质文件')
    }
    // 创建成功后回填附件映射（新记录无附件，保留编辑时的附件）
    if (!editingId.value) {
      certFiles.value = {}
    }
    editingId.value = saved.id
    formVisible.value = true
    loadData()
  } finally {
    saving.value = false
  }
}

// ---- 详情 ----
const detailVisible = ref(false)
const detailRow = ref(null)
const openDetail = (row) => {
  detailRow.value = row
  detailVisible.value = true
}

const detailEdit = () => {
  const row = detailRow.value
  detailVisible.value = false
  openEdit(row)
}

const detailDelete = async () => {
  const row = detailRow.value
  detailVisible.value = false
  await handleDelete(row)
}

// ---- PDF ----
const fetchPdfBlob = async (url, name) => {
  const resp = await fetch(url, {
    headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` },
  })
  if (!resp.ok) {
    const err = await resp.json().catch(() => null)
    ElMessage.error(err?.detail || 'PDF 生成失败')
    return null
  }
  return resp.blob()
}

const downloadPdf = async (row) => {
  const blob = await fetchPdfBlob(`/api/assessments/${row.id}/pdf`)
  if (!blob) return
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${row.assessment_no}_供应商考核评价表.pdf`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
const detailPdf = () => {
  downloadPdf(detailRow.value)
}

const detailPreviewPdf = async () => {
  const row = detailRow.value
  const blob = await fetchPdfBlob(`/api/assessments/${row.id}/pdf`)
  if (!blob) return
  const url = URL.createObjectURL(blob)
  window.open(url, '_blank')
}

// ---- 删除 ----
const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确定删除考核记录「${row.assessment_no}」吗？`, '提示', { type: 'warning' })
  await deleteAssessment(row.id)
  ElMessage.success('已删除')
  loadData()
}

onMounted(() => {
  loadSuppliers()
  loadData()
})
</script>

<style scoped>
.detail-title {
  font-size: 13px;
  color: #8a94a6;
  margin-bottom: 8px;
}
.cert-panel {
  padding: 4px 0;
}
.cert-title {
  font-size: 12px;
  color: #67c23a;
  margin-bottom: 6px;
}
.cert-row {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 26px;
}
.cert-check {
  width: 240px;
  margin-right: 0;
  flex-shrink: 0;
}
.cert-ops {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.file-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
}
.file-item {
  display: flex;
  align-items: center;
  gap: 10px;
}
.file-name {
  font-size: 13px;
  color: #1f2d3d;
  flex: 1;
}
.file-empty {
  color: #bbb;
  font-size: 13px;
  margin-bottom: 12px;
}
</style>
