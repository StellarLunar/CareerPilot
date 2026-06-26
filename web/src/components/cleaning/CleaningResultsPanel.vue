<script setup lang="ts">
import type { CleaningRecord } from '@/api/cleaning'
import type { CleaningStatusFilter } from '@/views/cleaning-view-model'

defineProps<{
  title: string
  records: CleaningRecord[]
  selectedIds: number[]
  keyword: string
  statusFilter: CleaningStatusFilter
  total: number
  page: number
  pageSize: number
}>()

defineEmits<{
  'update:keyword': [value: string]
  'update:statusFilter': [value: CleaningStatusFilter]
  'update:page': [value: number]
  selectionChange: [rows: CleaningRecord[]]
  review: [record: CleaningRecord, round: 'rule' | 'ai']
  bulkApprove: []
  bulkReject: []
}>()

const filters: CleaningStatusFilter[] = ['全部', '第一轮已通过', '第一轮未通过', 'AI已通过', 'AI未通过', '待人工复审']

function reasonText(record: CleaningRecord) {
  return record.failure_reasons.map((item) => item.message).filter(Boolean).join('；') || '暂无不通过原因'
}
</script>

<template>
  <article class="results-card" id="cleaning-review">
    <div class="section-head">
      <div>
        <span class="step-label">04</span>
        <h2>{{ title }}</h2>
        <p>同一张表展示第一轮状态、第二轮状态和中文不通过原因；支持人工双向改判。</p>
      </div>
      <div class="review-actions">
        <el-button :disabled="!selectedIds.length" @click="$emit('bulkReject')">批量不通过</el-button>
        <el-button type="primary" :disabled="!selectedIds.length" @click="$emit('bulkApprove')">批量通过</el-button>
      </div>
    </div>
    <div class="result-toolbar">
      <el-input :model-value="keyword" placeholder="搜索岗位、公司、城市或薪资" clearable @update:model-value="$emit('update:keyword', String($event))" />
      <el-segmented :model-value="statusFilter" :options="filters" @update:model-value="$emit('update:statusFilter', $event as CleaningStatusFilter)" />
    </div>
    <el-table
      :data="records"
      row-key="id"
      empty-text="当前范围暂无清洗结果"
      class="result-table"
      @selection-change="$emit('selectionChange', $event)"
    >
      <el-table-column type="selection" width="42" />
      <el-table-column prop="title" label="岗位" min-width="190" />
      <el-table-column prop="company" label="公司" min-width="150" />
      <el-table-column prop="rule_status_label" label="第一轮状态" width="116" />
      <el-table-column prop="ai_status_label" label="第二轮状态" width="116" />
      <el-table-column label="不通过原因" min-width="320">
        <template #default="{ row }">
          <span class="reason-text">{{ reasonText(row) }}</span>
          <p v-if="row.ai_summary" class="ai-summary">AI意见：{{ row.ai_summary }}</p>
        </template>
      </el-table-column>
      <el-table-column label="人工复审" width="210" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$emit('review', row, 'rule')">第一轮复审</el-button>
          <el-button size="small" :disabled="row.ai_status === 'not_started'" @click="$emit('review', row, 'ai')">第二轮复审</el-button>
        </template>
      </el-table-column>
    </el-table>
    <footer class="pagination-row">
      <span>共 {{ total }} 条，已选择 {{ selectedIds.length }} 条</span>
      <el-pagination background layout="prev, pager, next" :page-size="pageSize" :total="total" :current-page="page" @update:current-page="$emit('update:page', $event)" />
    </footer>
  </article>
</template>

<style scoped>
.results-card{padding:22px;border:1px solid #e4eaf0;border-radius:22px;background:#fff;box-shadow:0 14px 34px rgb(16 38 63 / 6%)}.section-head{display:flex;justify-content:space-between;gap:14px;margin-bottom:16px}.step-label{color:#0f9f98;font-size:12px;font-weight:900;letter-spacing:.16em}.section-head h2{margin:7px 0 0;color:#10263f}.section-head p{margin:6px 0 0;color:#718096}.review-actions{display:flex;gap:8px;align-items:flex-start}.result-toolbar{display:grid;grid-template-columns:minmax(260px,360px) minmax(0,1fr);gap:12px;margin-bottom:14px}.reason-text{color:#c2410c}.ai-summary{margin:5px 0 0;color:#6d5bd0}.pagination-row{display:flex;justify-content:space-between;gap:12px;align-items:center;margin-top:14px;color:#718096}.result-table{width:100%}@media(max-width:960px){.section-head,.pagination-row{display:grid}.result-toolbar{grid-template-columns:1fr;overflow-x:auto}.review-actions{justify-content:flex-start}}
</style>
