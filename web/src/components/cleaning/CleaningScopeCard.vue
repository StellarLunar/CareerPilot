<script setup lang="ts">
import type { CareerType, CleaningScope } from '@/api/cleaning'
import type { CrawlTask } from '@/api/crawl'

defineProps<{
  title: string
  careerTypes: CareerType[]
  careerTypeId?: number
  scopeType: CleaningScope
  crawlTaskId?: number
  batches: CrawlTask[]
  scopeOptions: Array<{ value: CleaningScope; label: string; tip: string }>
  canPreview: boolean
  confirmed: boolean
}>()

defineEmits<{
  'update:careerTypeId': [value: number | undefined]
  'update:scopeType': [value: CleaningScope]
  'update:crawlTaskId': [value: number | undefined]
  confirm: []
}>()
</script>

<template>
  <article class="scope-card" id="cleaning-scope">
    <div class="section-head">
      <div>
        <span class="step-label">01</span>
        <h2>{{ title }}</h2>
        <p>先选职业类型，再决定处理哪一批岗位数据；范围确认后才进入规则清洗。</p>
      </div>
      <el-tag :type="confirmed ? 'success' : 'info'" effect="light">{{ confirmed ? '范围已确认' : '等待确认' }}</el-tag>
    </div>
    <div class="scope-layout">
      <label class="field-card">
        <span>职业类型</span>
        <el-select :model-value="careerTypeId" placeholder="请选择职业类型" filterable @update:model-value="$emit('update:careerTypeId', $event)">
          <el-option v-for="item in careerTypes" :key="item.id" :label="item.name" :value="item.id" />
        </el-select>
      </label>
      <div class="scope-mode">
        <button
          v-for="item in scopeOptions"
          :key="item.value"
          type="button"
          :class="{ active: scopeType === item.value }"
          @click="$emit('update:scopeType', item.value)"
        >
          <strong>{{ item.label }}</strong>
          <small>{{ item.tip }}</small>
        </button>
      </div>
      <label v-if="scopeType === 'batch'" class="field-card wide">
        <span>抓取批次</span>
        <el-select :model-value="crawlTaskId" placeholder="请选择指定抓取批次" filterable @update:model-value="$emit('update:crawlTaskId', $event)">
          <el-option v-for="item in batches" :key="item.id" :label="item.batch_name" :value="item.id">
            <span>{{ item.batch_name }}</span>
            <small class="batch-meta">{{ item.keyword }} · {{ item.status_label }}</small>
          </el-option>
        </el-select>
      </label>
      <div class="scope-summary">
        <span>当前范围</span>
        <strong>{{ scopeOptions.find((item) => item.value === scopeType)?.label }}</strong>
        <p>{{ scopeOptions.find((item) => item.value === scopeType)?.tip }}</p>
        <el-button type="primary" :disabled="!canPreview" @click="$emit('confirm')">确认范围</el-button>
      </div>
    </div>
  </article>
</template>

<style scoped>
.scope-card{padding:22px;border:1px solid #e4eaf0;border-radius:22px;background:#fff;box-shadow:0 14px 34px rgb(16 38 63 / 6%)}.section-head{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;margin-bottom:18px}.step-label{display:inline-flex;margin-bottom:8px;color:#0f9f98;font-size:12px;font-weight:900;letter-spacing:.16em}.section-head h2{margin:0;color:#10263f;font-size:22px}.section-head p{margin:6px 0 0;color:#718096}.scope-layout{display:grid;grid-template-columns:260px minmax(0,1fr) 240px;gap:14px;align-items:stretch}.field-card,.scope-summary{display:grid;gap:10px;padding:14px;border:1px solid #e7edf2;border-radius:16px;background:#fbfdfe}.field-card span,.scope-summary span{color:#708095;font-size:13px;font-weight:800}.field-card.wide{grid-column:1 / 3}.scope-mode{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.scope-mode button{min-height:84px;padding:13px;border:1px solid #e2eaf0;border-radius:16px;text-align:left;background:#fff;cursor:pointer}.scope-mode button.active{border-color:#0f9f98;background:#eefaf8;box-shadow:0 10px 22px rgb(15 159 152 / 12%)}.scope-mode strong{display:block;color:#10263f}.scope-mode small{display:block;margin-top:7px;color:#7b8898;line-height:1.5}.scope-summary{grid-row:1 / 3;grid-column:3}.scope-summary strong{color:#10263f;font-size:20px}.scope-summary p{margin:0;color:#718096;line-height:1.6}.batch-meta{float:right;color:#8a97a8}@media(max-width:1180px){.scope-layout{grid-template-columns:1fr}.field-card.wide,.scope-summary{grid-column:auto;grid-row:auto}}@media(max-width:760px){.scope-mode{grid-template-columns:1fr}}
</style>
