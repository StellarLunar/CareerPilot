<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listCrawlTasks } from '@/api/crawl'
import type { CrawlTask } from '@/api/crawl'
import {
  activateCleaningRuleSet,
  createAiCleaningProfile,
  createCleaningRuleSet,
  createCleaningTask,
  listAiCleaningProfiles,
  listCareerTypes,
  listCleaningRecords,
  listCleaningRuleSets,
  listCleaningTasks,
  previewAiCleaning,
  previewCleaning,
  reviewCleaningRecord,
  runAiCleaningTask,
} from '@/api/cleaning'
import type {
  AiCleaningProfile,
  CareerType,
  CleaningPreview,
  CleaningRecord,
  CleaningRule,
  CleaningRuleSet,
  CleaningScope,
  CleaningTask,
} from '@/api/cleaning'
import AiCleaningPanel from '@/components/cleaning/AiCleaningPanel.vue'
import CleaningHero from '@/components/cleaning/CleaningHero.vue'
import CleaningMetricCards from '@/components/cleaning/CleaningMetricCards.vue'
import CleaningPreviewPanel from '@/components/cleaning/CleaningPreviewPanel.vue'
import CleaningResultsPanel from '@/components/cleaning/CleaningResultsPanel.vue'
import CleaningRuleWorkbench from '@/components/cleaning/CleaningRuleWorkbench.vue'
import CleaningScopeCard from '@/components/cleaning/CleaningScopeCard.vue'
import CleaningStageRail from '@/components/cleaning/CleaningStageRail.vue'
import type { AiFormState, CleaningMetric, CleaningStage, EditableRule } from '@/components/cleaning/types'
import {
  cleaningReasonText,
  clampPage,
  decideBulkReviewRound,
  filterCleaningRecords,
  getCleaningStage,
  paginateCleaningRecords,
} from './cleaning-view-model'
import type { CleaningStatusFilter } from './cleaning-view-model'

const loading = ref(false)
const rangeConfirmed = ref(false)
const careerTypes = ref<CareerType[]>([])
const crawlTasks = ref<CrawlTask[]>([])
const ruleSets = ref<CleaningRuleSet[]>([])
const tasks = ref<CleaningTask[]>([])
const records = ref<CleaningRecord[]>([])
const profiles = ref<AiCleaningProfile[]>([])
const careerTypeId = ref<number>()
const scopeType = ref<CleaningScope>('batch')
const crawlTaskId = ref<number>()
const preview = ref<CleaningPreview>()
const previewOffset = ref(0)
const selectedTask = ref<CleaningTask>()
const selectedRows = ref<CleaningRecord[]>([])
const resultKeyword = ref('')
const resultStatus = ref<CleaningStatusFilter>('全部')
const resultPage = ref(1)
const pageSize = 10
const reviewDialog = ref(false)
const activeRecord = ref<CleaningRecord>()
const reviewRound = ref<'rule' | 'ai'>('rule')
const reviewNote = ref('')
const reviewForm = reactive<Record<string, unknown>>({})
const aiEstimating = ref(false)
const aiRunning = ref(false)
const aiConfirmDialog = ref(false)
const aiEstimate = ref<{ count: number; model: string; estimated_tokens: number; estimated_cost: number }>()
const aiPendingProfile = ref<AiCleaningProfile>()

const rules = ref<EditableRule[]>([
  { name: '薪资标准化', phase: 'normalize', field: 'salary', operator: 'parse_salary', parameters: {}, valueText: '', enabled: true },
  { name: '城市范围', phase: 'filter', field: 'city', operator: 'in', parameters: {}, valueText: '深圳,广州', enabled: true },
  { name: '最低月薪', phase: 'filter', field: 'salary_min', operator: 'gte', parameters: {}, valueText: '10000', enabled: true },
  { name: '学历要求', phase: 'filter', field: 'education', operator: 'in', parameters: {}, valueText: '本科,硕士,博士', enabled: true },
  { name: '工作经验', phase: 'filter', field: 'experience', operator: 'in', parameters: {}, valueText: '不限,1年以内,1-3年,3-5年', enabled: true },
  { name: '公司人数', phase: 'filter', field: 'company_size', operator: 'in', parameters: {}, valueText: '20-99人,100-499人,500-999人,1000-9999人,10000人以上', enabled: true },
  { name: '岗位标题排除词', phase: 'filter', field: 'title', operator: 'not_contains_any', parameters: {}, valueText: '销售,客服,外包', enabled: true },
  { name: '岗位描述排除词', phase: 'filter', field: 'description', operator: 'not_contains_any', parameters: {}, valueText: '培训贷,电话邀约', enabled: true },
])

const aiForm = reactive<AiFormState>({
  name: 'AI第二轮清洗',
  target_role: '',
  focusText: '',
  blockersText: '',
  pass_score: 75,
  min_confidence: 0.8,
  model: '',
})

const scopeOptions: Array<{ value: CleaningScope; label: string; tip: string }> = [
  { value: 'batch', label: '指定抓取批次', tip: '只处理某一次抓取的数据' },
  { value: 'unprocessed', label: '全部未清洗', tip: '处理该职业类型下所有从未清洗的数据' },
  { value: 'rejected', label: '以前未通过', tip: '重新处理以前未通过或异常的数据' },
]

const filteredBatches = computed(() => crawlTasks.value.filter((item) => item.career_type_id === careerTypeId.value))
const currentCareerName = computed(() => careerTypes.value.find((item) => item.id === careerTypeId.value)?.name || '')
const currentBatchName = computed(() => filteredBatches.value.find((item) => item.id === crawlTaskId.value)?.batch_name || '')
const currentScopeLabel = computed(() => scopeOptions.find((item) => item.value === scopeType.value)?.label || '未选择范围')
const scopeReady = computed(() => Boolean(careerTypeId.value && (scopeType.value !== 'batch' || crawlTaskId.value)))
const canPreview = computed(() => scopeReady.value && rangeConfirmed.value)
const hasAiResult = computed(() => records.value.some((item) => item.ai_status && item.ai_status !== 'not_started'))
const rulePassedCount = computed(() => records.value.filter((item) => item.rule_status === 'passed').length)
const currentStage = computed(() => getCleaningStage({
  rangeConfirmed: rangeConfirmed.value,
  hasPreview: Boolean(preview.value),
  hasTask: Boolean(selectedTask.value),
  hasAiResult: hasAiResult.value,
  hasRecords: records.value.length > 0,
}))

const stages = computed<CleaningStage[]>(() => [
  { index: 1, title: '选择范围', description: rangeConfirmed.value ? '范围已确认' : '待确认范围', state: stageState(1) },
  { index: 2, title: '规则清洗', description: preview.value ? '已生成预览' : '等待开始', state: stageState(2) },
  { index: 3, title: 'AI复筛', description: selectedTask.value ? '可选步骤' : '第一轮后可用', state: stageState(3) },
  { index: 4, title: '人工复审', description: records.value.length ? '可处理结果' : '等待结果', state: stageState(4) },
])

const heroMetrics = computed<CleaningMetric[]>(() => [
  { label: '范围内记录', value: records.value.length, hint: '当前职业类型记录', tone: 'teal' },
  { label: '第一轮通过', value: rulePassedCount.value, hint: '已同步岗位库', tone: 'navy' },
  { label: '第一轮未通过', value: records.value.filter((item) => item.rule_status === 'rejected').length, hint: '可人工复审', tone: 'orange' },
  { label: 'AI通过', value: records.value.filter((item) => item.ai_status === 'passed').length, hint: '第二轮确认', tone: 'purple' },
])

const progress = computed(() => currentStage.value * 25)
const currentStageLabel = computed(() => stages.value[currentStage.value - 1]?.title || '选择范围')
const filteredRecords = computed(() => filterCleaningRecords(records.value, resultKeyword.value, resultStatus.value))
const pagedRecords = computed(() => paginateCleaningRecords(filteredRecords.value, resultPage.value, pageSize))
const previewSamples = computed(() => {
  if (!preview.value) return []
  const samples = preview.value.samples
  return samples.slice(previewOffset.value, previewOffset.value + 3)
})

onMounted(loadInitial)

watch(careerTypeId, async () => {
  resetRange()
  crawlTaskId.value = filteredBatches.value[0]?.id
  if (careerTypeId.value) await loadCareerData()
})

watch([scopeType, crawlTaskId], resetRange)
watch(filteredRecords, () => {
  resultPage.value = clampPage(resultPage.value, filteredRecords.value.length, pageSize)
})

function stageState(index: number): CleaningStage['state'] {
  if (index < currentStage.value) return 'done'
  if (index === currentStage.value) return 'active'
  return 'waiting'
}

function values(text: string) {
  return text.split(/[,，]/).map((item) => item.trim()).filter(Boolean)
}

function resetRange() {
  rangeConfirmed.value = false
  preview.value = undefined
  previewOffset.value = 0
  selectedRows.value = []
}

function confirmRange() {
  if (!careerTypeId.value) return ElMessage.warning('请先选择职业类型')
  if (scopeType.value === 'batch' && !crawlTaskId.value) return ElMessage.warning('请选择抓取批次')
  rangeConfirmed.value = true
  ElMessage.success('清洗范围已确认')
  document.getElementById('cleaning-rules')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function continueConfig() {
  const target = currentStage.value <= 1 ? 'cleaning-scope' : currentStage.value === 2 ? 'cleaning-rules' : currentStage.value === 3 ? 'cleaning-ai' : 'cleaning-review'
  document.getElementById(target)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function updateRule(index: number, patch: Partial<EditableRule>) {
  const current = rules.value[index]
  if (!current) return
  rules.value[index] = { ...current, ...patch }
  preview.value = undefined
  previewOffset.value = 0
}

function addRule() {
  rules.value.push({
    name: '自定义规则',
    phase: 'filter',
    field: 'title',
    operator: 'contains_any',
    parameters: {},
    valueText: '',
    enabled: false,
  })
}

function rulePayload(rule: EditableRule): CleaningRule {
  let parameters: Record<string, unknown> = {}
  if (['in', 'not_in', 'contains_any', 'contains_all', 'not_contains_any'].includes(rule.operator)) parameters = { values: values(rule.valueText) }
  if (['gte', 'lte', 'min_length', 'equals', 'regex'].includes(rule.operator)) parameters = { value: ['gte', 'lte', 'min_length'].includes(rule.operator) ? Number(rule.valueText) : rule.valueText }
  return { name: rule.name, phase: rule.phase, field: rule.field, operator: rule.operator, parameters, enabled: rule.enabled }
}

async function loadInitial() {
  loading.value = true
  try {
    const [types, batches] = await Promise.all([listCareerTypes(), listCrawlTasks(100)])
    careerTypes.value = types.items
    crawlTasks.value = batches.items
    careerTypeId.value = careerTypes.value[0]?.id
    crawlTaskId.value = filteredBatches.value[0]?.id
    if (careerTypeId.value) await loadCareerData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '清洗中心加载失败')
  } finally {
    loading.value = false
  }
}

async function loadCareerData() {
  if (!careerTypeId.value) return
  const [ruleData, taskData, recordData, profileData] = await Promise.all([
    listCleaningRuleSets(careerTypeId.value),
    listCleaningTasks(careerTypeId.value),
    listCleaningRecords(careerTypeId.value),
    listAiCleaningProfiles(careerTypeId.value),
  ])
  ruleSets.value = ruleData.items
  tasks.value = taskData.items
  records.value = recordData.items
  profiles.value = profileData.items
  selectedTask.value = tasks.value[0]
  aiForm.target_role = currentCareerName.value
}

async function createCurrentRuleSet() {
  if (!careerTypeId.value) throw new Error('请先选择职业类型')
  const created = await createCleaningRuleSet({
    name: (currentCareerName.value || '未命名职业类型') + '规则方案 ' + new Date().toLocaleString(),
    career_type_id: careerTypeId.value,
    description: '由清洗中心保存',
    groups: [{ name: '启用条件', logic: 'and', rules: rules.value.filter((item) => item.enabled).map(rulePayload) }],
  })
  await activateCleaningRuleSet(created.id)
  ruleSets.value.unshift(created)
  return created.id
}

async function handlePreview() {
  if (!rangeConfirmed.value) confirmRange()
  if (!scopeReady.value) return
  loading.value = true
  try {
    const ruleSetId = await createCurrentRuleSet()
    preview.value = await previewCleaning({
      rule_set_id: ruleSetId,
      career_type_id: careerTypeId.value as number,
      scope_type: scopeType.value,
      crawl_task_id: scopeType.value === 'batch' ? crawlTaskId.value : undefined,
    })
    previewOffset.value = 0
    ElMessage.success('预览完成，共' + preview.value.counts.total + '条数据')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '预览失败')
  } finally {
    loading.value = false
  }
}

async function startFirstRound() {
  if (!preview.value) {
    await handlePreview()
    if (!preview.value) return
  }
  loading.value = true
  try {
    const task = await createCleaningTask({
      rule_set_id: preview.value.rule_set_id,
      career_type_id: preview.value.career_type_id,
      scope_type: preview.value.scope_type,
      crawl_task_id: preview.value.crawl_task_id,
      preview_token: preview.value.preview_token,
    })
    selectedTask.value = task
    ElMessage.success('第一轮清洗已完成，通过' + task.passed_count + '条，未通过' + task.rejected_count + '条')
    await loadCareerData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '第一轮清洗失败')
  } finally {
    loading.value = false
  }
}

async function ensureProfile() {
  if (!careerTypeId.value) throw new Error('请先选择职业类型')
  const current = profiles.value[0]
  if (current) return current
  const created = await createAiCleaningProfile({
    career_type_id: careerTypeId.value,
    name: aiForm.name,
    target_role: aiForm.target_role,
    focus: values(aiForm.focusText),
    blockers: values(aiForm.blockersText),
    pass_score: aiForm.pass_score,
    min_confidence: aiForm.min_confidence,
    model: aiForm.model,
  })
  profiles.value.unshift(created)
  return created
}

async function startAi() {
  if (!selectedTask.value) return ElMessage.warning('请先完成第一轮清洗')
  aiEstimating.value = true
  try {
    const profile = await ensureProfile()
    const estimate = await previewAiCleaning(selectedTask.value.id, profile.id)
    aiPendingProfile.value = profile
    aiEstimate.value = estimate
    aiConfirmDialog.value = true
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : 'AI费用预估失败')
  } finally {
    aiEstimating.value = false
  }
}

async function confirmAiStart() {
  if (!selectedTask.value || !aiPendingProfile.value || !aiEstimate.value) return ElMessage.warning('请先完成AI费用预估')
  aiConfirmDialog.value = false
  aiRunning.value = true
  try {
    await runAiCleaningTask({ cleaning_task_id: selectedTask.value.id, profile_id: aiPendingProfile.value.id, confirmed: true })
    ElMessage.success('AI第二轮清洗已完成')
    await loadCareerData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : 'AI清洗失败')
  } finally {
    aiRunning.value = false
  }
}

function rotatePreviewSamples() {
  if (!preview.value?.samples.length) return
  previewOffset.value = (previewOffset.value + 3) % preview.value.samples.length
}

function openReview(record: CleaningRecord, round: 'rule' | 'ai') {
  activeRecord.value = record
  reviewRound.value = round
  Object.keys(reviewForm).forEach((key) => delete reviewForm[key])
  Object.assign(reviewForm, record.cleaned, {
    title: record.cleaned.title || record.title,
    salary: record.cleaned.salary || record.salary,
  })
  reviewNote.value = ''
  reviewDialog.value = true
}

async function submitReview(decision: 'approve' | 'reject') {
  if (!activeRecord.value) return
  try {
    await reviewCleaningRecord(activeRecord.value.id, { round: reviewRound.value, decision, edited_fields: { ...reviewForm }, note: reviewNote.value })
    reviewDialog.value = false
    ElMessage.success(decision === 'approve' ? '已人工改判为通过' : '已人工改判为不通过')
    await loadCareerData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '人工复审失败')
  }
}

async function submitBulkReview(decision: 'approve' | 'reject') {
  if (!selectedRows.value.length) return ElMessage.warning('请先选择需要复审的岗位')
  let round: 'rule' | 'ai'
  try {
    round = decideBulkReviewRound(selectedRows.value)
  } catch (error) {
    return ElMessage.warning(error instanceof Error ? error.message : '不能同时批量处理不同复审轮次的岗位')
  }
  const actionLabel = decision === 'approve' ? '批量通过' : '批量不通过'
  try {
    await ElMessageBox({
      title: '确认人工复审',
      message: '将对' + selectedRows.value.length + '条岗位执行“' + actionLabel + '”，作用轮次为' + (round === 'rule' ? '第一轮' : '第二轮') + '。',
      showCancelButton: true,
      confirmButtonText: '确认提交',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  loading.value = true
  try {
    const results = await Promise.allSettled(selectedRows.value.map((record) => reviewCleaningRecord(record.id, { round, decision, edited_fields: record.cleaned, note: actionLabel })))
    const successCount = results.filter((item) => item.status === 'fulfilled').length
    const failedCount = results.length - successCount
    if (failedCount) ElMessage.warning('批量复审完成：成功' + successCount + '条，失败' + failedCount + '条')
    else ElMessage.success('批量复审完成：成功' + successCount + '条')
    selectedRows.value = []
    await loadCareerData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '批量复审失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="cleaning-page" v-loading="loading">
     <CleaningHero
       aria-label="本次清洗任务"
       eyebrow="岗位数据治理"
      title="清洗中心"
      description="按职业类型与数据范围，完成规则清洗、AI 复筛和人工复审，把真正有效的岗位沉淀到岗位工作台。"
      :career-name="currentCareerName"
      :batch-name="currentBatchName"
      :scope-label="currentScopeLabel"
      :current-stage-label="currentStageLabel"
      :progress="progress"
      :metrics="heroMetrics"
      @refresh="loadCareerData"
      @continue="continueConfig"
    />
    <CleaningStageRail :stages="stages" />
    <CleaningScopeCard
      title="选择清洗范围"
      :career-types="careerTypes"
      :career-type-id="careerTypeId"
      :scope-type="scopeType"
      :crawl-task-id="crawlTaskId"
      :batches="filteredBatches"
      :scope-options="scopeOptions"
      :can-preview="scopeReady"
      :confirmed="rangeConfirmed"
      @update:career-type-id="careerTypeId = $event"
      @update:scope-type="scopeType = $event"
      @update:crawl-task-id="crawlTaskId = $event"
      @confirm="confirmRange"
    />
    <CleaningMetricCards :metrics="heroMetrics" />
    <section class="workbench-grid">
      <CleaningRuleWorkbench
        title="第一轮规则清洗"
        :rules="rules"
        :can-preview="canPreview"
        :preview="preview"
        @preview="handlePreview"
        @start="startFirstRound"
        @add-rule="addRule"
        @update-rule="updateRule"
      />
      <CleaningPreviewPanel title="实时预览" :preview="preview" :samples="previewSamples" @rotate="rotatePreviewSamples" />
    </section>
     <AiCleaningPanel
       v-model:form="aiForm"
       title="第二轮 AI 复筛"
       :disabled="!selectedTask"
       :passed-count="rulePassedCount"
       :estimating="aiEstimating"
       :running="aiRunning"
       @start="startAi"
     />
     <el-dialog
       v-model="aiConfirmDialog"
       width="620px"
       class="ai-confirm-dialog"
       :show-close="!aiRunning"
       :close-on-click-modal="!aiRunning"
       :close-on-press-escape="!aiRunning"
     >
       <template #header>
         <div class="ai-confirm-head">
           <span>AI 复筛确认</span>
           <strong>即将启动第二轮 AI 复筛</strong>
           <p>启动前请确认本次调用规模和费用，确认后系统会自动执行 AI 清洗。</p>
         </div>
       </template>
       <div class="ai-confirm-body" v-if="aiEstimate">
         <div class="ai-confirm-metrics">
           <div>
             <span>预计处理岗位</span>
             <strong>{{ aiEstimate.count }}</strong>
           </div>
           <div>
             <span>使用模型</span>
             <strong>{{ aiEstimate.model || '默认模型' }}</strong>
           </div>
           <div>
             <span>预计 Token</span>
             <strong>{{ aiEstimate.estimated_tokens }}</strong>
           </div>
           <div>
             <span>预估费用</span>
             <strong>¥{{ aiEstimate.estimated_cost }}</strong>
           </div>
         </div>
         <div class="ai-confirm-notice">
           <p>AI 通过后会更新第二轮状态；AI 明确拒绝的岗位会从岗位工作台移出，并进入人工复审。</p>
           <p>AI 调用异常不会永久淘汰岗位，只会标记异常并保留复审入口。</p>
         </div>
       </div>
       <template #footer>
         <el-button :disabled="aiRunning" @click="aiConfirmDialog = false">取消</el-button>
         <el-button type="primary" :loading="aiRunning" @click="confirmAiStart">确认启动 AI</el-button>
       </template>
     </el-dialog>
     <CleaningResultsPanel
       data-columns="第一轮状态 第二轮状态 不通过原因 人工复审 批量通过 批量不通过"
       title="清洗结果与人工复审"
      :records="pagedRecords"
      :selected-ids="selectedRows.map((item) => item.id)"
      :keyword="resultKeyword"
      :status-filter="resultStatus"
      :total="filteredRecords.length"
      :page="resultPage"
      :page-size="pageSize"
      @update:keyword="resultKeyword = $event; resultPage = 1"
      @update:status-filter="resultStatus = $event; resultPage = 1"
      @update:page="resultPage = $event"
      @selection-change="selectedRows = $event"
      @review="openReview"
      @bulk-approve="submitBulkReview('approve')"
      @bulk-reject="submitBulkReview('reject')"
    />
    <el-dialog v-model="reviewDialog" :title="(reviewRound === 'rule' ? '第一轮' : '第二轮') + '人工复审'" width="720px">
      <el-alert
        v-if="activeRecord"
        :title="'当前状态：' + (reviewRound === 'rule' ? activeRecord.rule_status_label : activeRecord.ai_status_label)"
        :description="reviewRound === 'rule' ? cleaningReasonText(activeRecord) : (activeRecord.ai_summary || '暂无AI意见')"
        type="warning"
        :closable="false"
      />
      <div class="review-grid">
        <el-form-item label="岗位标题"><el-input v-model="reviewForm.title" /></el-form-item>
        <el-form-item label="薪资"><el-input v-model="reviewForm.salary" /></el-form-item>
        <el-form-item label="城市"><el-input v-model="reviewForm.city" /></el-form-item>
        <el-form-item label="学历"><el-input v-model="reviewForm.education" /></el-form-item>
        <el-form-item label="工作经验"><el-input v-model="reviewForm.experience" /></el-form-item>
        <el-form-item label="公司人数"><el-input v-model="reviewForm.company_size" /></el-form-item>
        <el-form-item class="wide" label="复审备注"><el-input v-model="reviewNote" type="textarea" :rows="3" placeholder="请输入人工复审说明" /></el-form-item>
      </div>
      <template #footer>
        <el-button type="danger" plain @click="submitReview('reject')">改判为不通过</el-button>
        <el-button type="primary" @click="submitReview('approve')">改判为通过</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.cleaning-page{min-height:100%;display:grid;gap:18px;padding:24px;background:#f5f8fa;color:#10263f}.workbench-grid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(360px,.8fr);gap:18px}.review-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:18px}.review-grid .wide{grid-column:1 / -1}:deep(.el-button--primary){--el-button-bg-color:#0f9f98;--el-button-border-color:#0f9f98;--el-button-hover-bg-color:#0b8f88;--el-button-hover-border-color:#0b8f88}:deep(.el-switch.is-checked .el-switch__core){background:#0f9f98;border-color:#0f9f98}:deep(.el-segmented){--el-segmented-item-selected-color:#0f9f98;--el-segmented-item-selected-bg-color:#e7f8f6}:deep(.ai-confirm-dialog){overflow:hidden;border-radius:26px;background:#f8fbfc;box-shadow:0 26px 80px rgb(16 38 63 / 24%)}:deep(.ai-confirm-dialog .el-dialog__header){padding:0;margin:0}:deep(.ai-confirm-dialog .el-dialog__body){padding:20px 22px 8px}:deep(.ai-confirm-dialog .el-dialog__footer){padding:14px 22px 22px}.ai-confirm-head{padding:24px 26px;background:radial-gradient(circle at top right,rgb(15 159 152 / 35%),transparent 34%),linear-gradient(135deg,#10263f,#123b54);color:#fff}.ai-confirm-head span{display:inline-flex;margin-bottom:12px;padding:6px 10px;border-radius:999px;background:rgb(117 238 226 / 15%);color:#75eee2;font-size:12px;font-weight:900;letter-spacing:.12em}.ai-confirm-head strong{display:block;font-size:24px}.ai-confirm-head p{margin:8px 0 0;color:#c6dbe5}.ai-confirm-body{display:grid;gap:14px}.ai-confirm-metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.ai-confirm-metrics div{min-height:88px;padding:14px;border:1px solid #dbe9ef;border-radius:18px;background:#fff}.ai-confirm-metrics span{display:block;margin-bottom:8px;color:#708095;font-size:12px;font-weight:800}.ai-confirm-metrics strong{display:block;color:#10263f;font-size:22px;word-break:break-word}.ai-confirm-notice{padding:14px 16px;border:1px solid #c9eee9;border-radius:18px;background:#eefbf9;color:#31556d}.ai-confirm-notice p{margin:0;line-height:1.75}.ai-confirm-notice p + p{margin-top:4px}@media(max-width:1180px){.workbench-grid{grid-template-columns:1fr}}@media(max-width:720px){.cleaning-page{padding:14px}.review-grid{grid-template-columns:1fr}.ai-confirm-metrics{grid-template-columns:1fr 1fr}.ai-confirm-head strong{font-size:20px}}
</style>
