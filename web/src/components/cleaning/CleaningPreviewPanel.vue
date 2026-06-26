<script setup lang="ts">
import type { CleaningPreview } from '@/api/cleaning'

defineProps<{ title: string; preview?: CleaningPreview; samples: CleaningPreview['samples'] }>()
defineEmits<{ rotate: [] }>()
</script>

<template>
  <article class="preview-card">
    <div class="section-head">
      <div>
        <span class="step-label">预览</span>
        <h2>{{ title }}</h2>
        <p>未通过样例会展示完整中文原因，便于启动前快速调整规则。</p>
      </div>
      <el-button :disabled="!preview || preview.samples.length <= samples.length" @click="$emit('rotate')">换一批</el-button>
    </div>
    <div v-if="!preview" class="empty-preview">
      <strong>等待预览</strong>
      <span>确认范围并点击“预览结果”后，这里会展示通过与未通过样例。</span>
    </div>
    <div v-else class="sample-list">
      <article v-for="sample in samples" :key="sample.job_career_record_id" class="sample-card" :class="{ rejected: sample.failure_reasons.length }">
        <div class="sample-top">
          <strong>{{ sample.title || '未命名岗位' }}</strong>
          <el-tag :type="sample.failure_reasons.length ? 'danger' : 'success'" effect="light">{{ sample.outcome_label }}</el-tag>
        </div>
        <p>{{ sample.company || '未知公司' }}</p>
        <ul v-if="sample.failure_reasons.length">
          <li v-for="reason in sample.failure_reasons" :key="String(reason.rule_id) + reason.message">{{ reason.message }}</li>
        </ul>
        <span v-else class="passed-text">全部启用规则均已通过</span>
      </article>
    </div>
  </article>
</template>

<style scoped>
.preview-card{padding:22px;border:1px solid #e4eaf0;border-radius:22px;background:#fff;box-shadow:0 14px 34px rgb(16 38 63 / 6%)}.section-head{display:flex;justify-content:space-between;gap:14px;margin-bottom:16px}.step-label{color:#0f9f98;font-size:12px;font-weight:900;letter-spacing:.16em}.section-head h2{margin:7px 0 0;color:#10263f}.section-head p{margin:6px 0 0;color:#718096}.empty-preview{min-height:260px;display:grid;place-items:center;text-align:center;color:#8a97a8;border:1px dashed #d8e2ea;border-radius:18px;background:#fbfdfe}.empty-preview strong{display:block;color:#10263f;font-size:20px}.sample-list{display:grid;gap:12px}.sample-card{padding:14px;border:1px solid #dbeee9;border-radius:17px;background:#f7fffd}.sample-card.rejected{border-color:#ffd4bd;background:#fff8f3}.sample-top{display:flex;justify-content:space-between;gap:10px;align-items:center}.sample-top strong{color:#10263f}.sample-card p{margin:6px 0;color:#76849a}.sample-card ul{margin:10px 0 0;padding-left:18px;color:#c2410c;line-height:1.65}.passed-text{display:inline-flex;margin-top:8px;color:#0f8f6f;font-weight:800}
</style>
