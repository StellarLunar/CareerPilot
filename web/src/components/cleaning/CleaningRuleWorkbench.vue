<script setup lang="ts">
import type { CleaningPreview } from '@/api/cleaning'
import type { EditableRule } from './types'

defineProps<{
  title: string
  rules: EditableRule[]
  canPreview: boolean
  preview?: CleaningPreview
}>()

defineEmits<{
  preview: []
  start: []
  addRule: []
  updateRule: [index: number, patch: Partial<EditableRule>]
}>()

const fields = [
  ['salary', '薪资原文'],
  ['salary_min', '最低月薪'],
  ['city', '城市'],
  ['education', '学历要求'],
  ['experience', '工作经验'],
  ['company_size', '公司人数'],
  ['title', '岗位标题'],
  ['description', '岗位描述'],
]
const operators = [
  ['parse_salary', '解析薪资'],
  ['in', '属于范围'],
  ['not_in', '不属于范围'],
  ['contains_any', '包含任一'],
  ['contains_all', '包含全部'],
  ['not_contains_any', '不包含任一'],
  ['gte', '大于等于'],
  ['lte', '小于等于'],
  ['required', '必填'],
  ['regex', '正则匹配'],
]
</script>

<template>
  <article class="rule-card" id="cleaning-rules">
    <div class="section-head">
      <div>
        <span class="step-label">02</span>
        <h2>{{ title }}</h2>
        <p>规则以自然语言方式呈现，只执行右侧开关已开启的条件。</p>
      </div>
      <div class="head-actions">
        <el-button @click="$emit('addRule')">添加规则</el-button>
        <el-button :disabled="!canPreview" @click="$emit('preview')">预览结果</el-button>
        <el-button type="primary" :disabled="!canPreview" @click="$emit('start')">确认并开始第一轮</el-button>
      </div>
    </div>
    <div class="rule-list">
      <article v-for="(rule, index) in rules" :key="rule.name + '-' + index" class="rule-row" :class="{ disabled: !rule.enabled }">
        <div class="rule-icon">{{ index + 1 }}</div>
        <div class="rule-main">
          <div class="rule-name-line">
            <el-input :model-value="rule.name" placeholder="规则名称" @update:model-value="$emit('updateRule', index, { name: String($event) })" />
            <el-switch :model-value="rule.enabled" active-text="启用" inactive-text="关闭" @update:model-value="$emit('updateRule', index, { enabled: Boolean($event) })" />
          </div>
          <div class="rule-sentence">
            <span>当</span>
            <el-select :model-value="rule.field" @update:model-value="$emit('updateRule', index, { field: String($event) })">
              <el-option v-for="item in fields" :key="item[0]" :label="item[1]" :value="item[0]" />
            </el-select>
            <el-select :model-value="rule.operator" @update:model-value="$emit('updateRule', index, { operator: String($event) })">
              <el-option v-for="item in operators" :key="item[0]" :label="item[1]" :value="item[0]" />
            </el-select>
            <el-input
              :model-value="rule.valueText"
              :disabled="['required', 'parse_salary'].includes(rule.operator)"
              placeholder="要求值，多个值用逗号分隔"
              @update:model-value="$emit('updateRule', index, { valueText: String($event) })"
            />
          </div>
        </div>
      </article>
    </div>
    <footer class="rule-summary">
      <span v-if="preview">已预览 {{ preview.counts.total }} 条：通过 {{ preview.counts.passed }} 条，未通过 {{ preview.counts.rejected }} 条，异常 {{ preview.counts.error }} 条</span>
      <span v-else>完成范围确认后，可以先预览再启动第一轮清洗。</span>
    </footer>
  </article>
</template>

<style scoped>
.rule-card{padding:22px;border:1px solid #e4eaf0;border-radius:22px;background:#fff;box-shadow:0 14px 34px rgb(16 38 63 / 6%)}.section-head{display:flex;justify-content:space-between;gap:14px;margin-bottom:16px}.step-label{color:#0f9f98;font-size:12px;font-weight:900;letter-spacing:.16em}.section-head h2{margin:7px 0 0;color:#10263f}.section-head p{margin:6px 0 0;color:#718096}.head-actions{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:8px}.rule-list{display:grid;gap:10px}.rule-row{display:grid;grid-template-columns:42px minmax(0,1fr);gap:12px;padding:14px;border:1px solid #e7edf2;border-radius:18px;background:#fbfdfe}.rule-row.disabled{opacity:.62}.rule-icon{width:36px;height:36px;display:grid;place-items:center;border-radius:12px;color:#fff;background:#0f9f98;font-weight:900}.rule-main{display:grid;gap:10px}.rule-name-line{display:grid;grid-template-columns:minmax(0,1fr) 112px;gap:10px;align-items:center}.rule-sentence{display:grid;grid-template-columns:26px 150px 150px minmax(180px,1fr);gap:8px;align-items:center;color:#718096}.rule-summary{margin-top:14px;padding:12px;border-radius:14px;color:#536174;background:#f4faf9}@media(max-width:940px){.section-head{display:grid}.head-actions{justify-content:flex-start}.rule-sentence{grid-template-columns:1fr 1fr}.rule-sentence>span{display:none}}@media(max-width:620px){.rule-row{grid-template-columns:1fr}.rule-icon{display:none}.rule-name-line,.rule-sentence{grid-template-columns:1fr}}
</style>
