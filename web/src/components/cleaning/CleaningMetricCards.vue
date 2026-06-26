<script setup lang="ts">
import type { CleaningMetric } from './types'

defineProps<{ metrics: CleaningMetric[] }>()
</script>

<template>
  <section class="metric-grid">
    <article v-for="item in metrics" :key="item.label" class="metric-card" :class="item.tone">
      <span>{{ item.label }}</span>
      <strong>{{ item.value }}</strong>
      <small>{{ item.hint }}</small>
    </article>
  </section>
</template>

<style scoped>
.metric-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.metric-card{padding:18px;border:1px solid #e4eaf0;border-radius:18px;background:#fff;box-shadow:0 10px 26px rgb(16 38 63 / 5%)}.metric-card span{display:block;color:#76849a;font-size:13px}.metric-card strong{display:block;margin-top:8px;color:#10263f;font-size:30px;letter-spacing:-.03em}.metric-card small{display:block;margin-top:4px;color:#9aa6b7}.metric-card.teal{background:linear-gradient(135deg,#fff,#eefaf8)}.metric-card.orange{background:linear-gradient(135deg,#fff,#fff7ed)}.metric-card.purple{background:linear-gradient(135deg,#fff,#f6f2ff)}@media(max-width:980px){.metric-grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:620px){.metric-grid{grid-template-columns:1fr}}
</style>
