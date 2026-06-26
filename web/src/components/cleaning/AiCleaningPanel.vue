<script setup lang="ts">
import type { AiFormState } from './types'

defineProps<{ title: string; disabled: boolean; passedCount: number; estimating: boolean; running: boolean }>()
const form = defineModel<AiFormState>('form', { required: true })
defineEmits<{ start: [] }>()
</script>

<template>
  <article class="ai-card" id="cleaning-ai">
    <div v-if="running" class="ai-running-overlay">
      <span class="ai-spinner" />
      <strong>AI 正在复筛岗位，请不要重复提交</strong>
      <p>系统会根据分数、置信度和否决项给出第二轮结论。</p>
    </div>
    <div class="ai-copy">
      <span class="step-label">03</span>
      <h2>{{ title }}</h2>
      <p>AI只复筛第一轮已通过的数据。启动前会展示岗位数量、模型、Token和费用，并要求确认。</p>
      <div class="ai-stats">
        <span>待复筛岗位</span>
        <strong>{{ passedCount }}</strong>
      </div>
    </div>
    <div class="ai-form">
      <el-input v-model="form.target_role" placeholder="目标岗位或方向" />
      <el-input v-model="form.focusText" placeholder="重点关注条件，用逗号分隔" />
      <el-input v-model="form.blockersText" placeholder="明确否决项，用逗号分隔" />
      <div class="number-row">
        <label><span>通过分数</span><el-input-number v-model="form.pass_score" :min="0" :max="100" /></label>
        <label><span>最低置信度</span><el-input-number v-model="form.min_confidence" :min="0" :max="1" :step="0.05" /></label>
      </div>
      <el-input v-model="form.model" placeholder="模型，可留空使用默认配置" />
      <el-button
        type="primary"
        :loading="estimating || running"
        :disabled="disabled || estimating || running"
        @click="$emit('start')"
      >
        {{ estimating ? '正在预估费用…' : running ? '正在启动 AI…' : '预估费用并启动 AI' }}
      </el-button>
    </div>
  </article>
</template>

<style scoped>
.ai-card{position:relative;overflow:hidden;display:grid;grid-template-columns:minmax(280px,.85fr) minmax(0,1.4fr);gap:18px;padding:22px;border:1px solid #d8e8ef;border-radius:22px;background:linear-gradient(135deg,#10263f,#173d56);box-shadow:0 16px 38px rgb(16 38 63 / 16%)}.step-label{color:#75eee2;font-size:12px;font-weight:900;letter-spacing:.16em}.ai-copy h2{margin:8px 0;color:#fff}.ai-copy p{margin:0;color:#b7cfda;line-height:1.8}.ai-stats{display:inline-grid;margin-top:24px;padding:16px 22px;border-radius:18px;background:rgb(255 255 255 / 9%)}.ai-stats span{color:#a9c4d2}.ai-stats strong{color:#fff;font-size:34px}.ai-form{display:grid;gap:10px;padding:16px;border-radius:18px;background:#fff}.number-row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.number-row label{display:grid;gap:7px;color:#708095;font-size:13px;font-weight:800}.ai-running-overlay{position:absolute;inset:0;z-index:3;display:grid;place-items:center;align-content:center;gap:10px;padding:24px;text-align:center;background:linear-gradient(135deg,rgb(16 38 63 / 88%),rgb(15 159 152 / 78%));backdrop-filter:blur(5px);color:#fff}.ai-running-overlay strong{font-size:20px}.ai-running-overlay p{margin:0;color:#d8fffb}.ai-spinner{width:42px;height:42px;border-radius:999px;border:4px solid rgb(255 255 255 / 28%);border-top-color:#fff;animation:ai-spin .8s linear infinite}@keyframes ai-spin{to{transform:rotate(360deg)}}@media(max-width:900px){.ai-card{grid-template-columns:1fr}.number-row{grid-template-columns:1fr}}
</style>
