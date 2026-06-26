<script setup lang="ts">
import type { CleaningStage } from './types'

defineProps<{ stages: CleaningStage[] }>()
</script>

<template>
  <section class="stage-rail" aria-label="清洗流程">
    <article v-for="stage in stages" :key="stage.index" class="stage-card" :class="stage.state">
      <span class="stage-index">{{ stage.index }}</span>
      <div>
        <h3>{{ stage.title }}</h3>
        <p>{{ stage.description }}</p>
      </div>
    </article>
  </section>
</template>

<style scoped>
.stage-rail{display:grid;grid-template-columns:repeat(4,minmax(210px,1fr));gap:14px}.stage-card{position:relative;display:flex;align-items:center;gap:14px;min-height:94px;padding:18px;border:1px solid #e4eaf0;border-radius:20px;background:#fff;box-shadow:0 12px 30px rgb(16 38 63 / 6%)}.stage-card::after{content:'';position:absolute;right:-14px;top:50%;width:14px;height:2px;background:#d8e1e8}.stage-card:last-child::after{display:none}.stage-index{width:42px;height:42px;display:grid;place-items:center;border-radius:50%;color:#5b687a;background:#e9eef4;font-size:18px;font-weight:900}.stage-card h3{margin:0;color:#10263f;font-size:16px}.stage-card p{margin:5px 0 0;color:#78869a;font-size:13px}.stage-card.active{border-color:#9ad8d4;background:linear-gradient(135deg,#fff,#effaf8)}.stage-card.active .stage-index{color:#fff;background:#0f9f98;box-shadow:0 8px 20px rgb(15 159 152 / 28%)}.stage-card.done .stage-index{color:#0f9f98;background:#e2f7f5}@media(max-width:1120px){.stage-rail{overflow-x:auto;grid-template-columns:repeat(4,220px);padding-bottom:4px}.stage-card::after{display:none}}
</style>
