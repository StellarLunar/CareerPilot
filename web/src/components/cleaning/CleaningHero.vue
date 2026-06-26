<script setup lang="ts">
import type { CleaningMetric } from './types'

defineProps<{
  eyebrow: string
  title: string
  description: string
  careerName: string
  batchName: string
  scopeLabel: string
  currentStageLabel: string
  progress: number
  metrics: CleaningMetric[]
}>()

defineEmits<{ refresh: []; continue: [] }>()
</script>

<template>
  <section class="cleaning-hero">
    <div class="hero-copy">
      <span class="hero-eyebrow">{{ eyebrow }}</span>
      <h1>{{ title }}</h1>
      <p>{{ description }}</p>
      <div class="hero-chips">
        <span>{{ careerName || '未选择职业类型' }}</span>
        <span>{{ batchName || scopeLabel }}</span>
        <span>{{ scopeLabel }}</span>
      </div>
      <div class="data-flow" aria-hidden="true">
        <span></span><i></i><span></span><i></i><span></span>
      </div>
    </div>
    <aside class="task-card">
      <div class="task-card-head">
        <div>
          <small>本次清洗任务</small>
          <strong>{{ currentStageLabel }}</strong>
        </div>
        <div class="progress-ring" :style="{ '--progress': progress + '%' }">
          <span>{{ progress }}%</span>
        </div>
      </div>
      <div class="hero-metrics">
        <article v-for="item in metrics.slice(0, 2)" :key="item.label">
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
        </article>
      </div>
      <div class="hero-actions">
        <button class="ghost-button" type="button" @click="$emit('refresh')">刷新数据</button>
        <button class="primary-button" type="button" @click="$emit('continue')">继续配置</button>
      </div>
    </aside>
  </section>
</template>

<style scoped>
.cleaning-hero{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(360px,.85fr);gap:18px;padding:24px;border:1px solid rgb(228 234 240 / 90%);border-radius:24px;background:linear-gradient(135deg,#fff 0%,#f7fbfb 48%,#edf8f7 100%);box-shadow:0 18px 48px rgb(16 38 63 / 9%);overflow:hidden}.hero-copy{position:relative;min-height:210px}.hero-eyebrow{display:inline-flex;padding:7px 12px;border-radius:999px;color:#0f9f98;background:#e5f6f4;font-weight:800;font-size:13px}.hero-copy h1{margin:18px 0 8px;color:#10263f;font-size:38px;letter-spacing:-.04em}.hero-copy p{max-width:650px;margin:0;color:#536174;font-size:15px;line-height:1.8}.hero-chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}.hero-chips span{padding:8px 12px;border:1px solid #dbe9ec;border-radius:999px;color:#385166;background:#fff;font-weight:700}.data-flow{position:absolute;right:24px;bottom:18px;display:flex;align-items:center;gap:12px;opacity:.8}.data-flow span{width:58px;height:38px;border:1px solid #b8dcdd;border-radius:14px;background:#fff;box-shadow:0 10px 24px rgb(15 159 152 / 12%)}.data-flow i{width:52px;height:2px;background:linear-gradient(90deg,#0f9f98,transparent)}.task-card{display:grid;gap:18px;padding:22px;border-radius:22px;color:#fff;background:radial-gradient(circle at 78% 16%,rgb(15 159 152 / 32%),transparent 30%),linear-gradient(145deg,#10263f,#163b54);box-shadow:0 18px 44px rgb(16 38 63 / 20%)}.task-card-head{display:flex;justify-content:space-between;gap:16px;align-items:center}.task-card small{display:block;color:#9fc4d3}.task-card strong{display:block;margin-top:6px;font-size:22px}.progress-ring{--progress:0%;width:86px;height:86px;display:grid;place-items:center;border-radius:50%;background:conic-gradient(#0fdfc9 var(--progress),rgb(255 255 255 / 13%) 0)}.progress-ring span{width:64px;height:64px;display:grid;place-items:center;border-radius:50%;background:#10263f;font-weight:900}.hero-metrics{display:grid;grid-template-columns:1fr 1fr;gap:12px}.hero-metrics article{padding:13px;border:1px solid rgb(255 255 255 / 13%);border-radius:16px;background:rgb(255 255 255 / 8%)}.hero-metrics span{display:block;color:#afc9d7;font-size:12px}.hero-metrics strong{font-size:24px}.hero-actions{display:flex;justify-content:flex-end;gap:10px}.ghost-button,.primary-button{height:38px;padding:0 15px;border-radius:12px;cursor:pointer;font-weight:800}.ghost-button{border:1px solid rgb(255 255 255 / 24%);color:#dff8f5;background:transparent}.primary-button{border:0;color:#10263f;background:#fff}@media(max-width:1160px){.cleaning-hero{grid-template-columns:1fr}.task-card{grid-template-columns:1fr}.data-flow{position:static;margin-top:22px}}@media(max-width:720px){.cleaning-hero{padding:18px;border-radius:18px}.hero-copy h1{font-size:30px}.hero-metrics{grid-template-columns:1fr}.data-flow{display:none}}
</style>
