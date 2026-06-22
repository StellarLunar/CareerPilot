<script setup lang="ts">
import { computed } from 'vue'

import type { Resume } from '@/api/types'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps<{ resume: Resume | null }>()
const emit = defineEmits<{ edit: [resume: Resume]; duplicate: [resume: Resume] }>()
const previewHtml = computed(() => renderMarkdown(props.resume?.content || ''))
</script>

<template>
  <section class="preview-panel" data-test="resume-preview">
    <header class="preview-heading">
      <div>
        <small>所选版本</small>
        <h2>简历预览</h2>
      </div>
      <span v-if="resume">{{ resume.content_format.toUpperCase() }}</span>
    </header>
    <div v-if="resume" class="paper-shell">
      <article class="resume-paper" v-html="previewHtml"></article>
    </div>
    <div v-else class="preview-empty">选择一份简历后查看内容预览</div>
    <footer v-if="resume" class="preview-actions">
      <button type="button" class="primary" @click="emit('edit', resume)">编辑简历</button>
      <button type="button" @click="emit('duplicate', resume)">复制为新版本</button>
    </footer>
  </section>
</template>

<style scoped>
.preview-panel { min-width: 0; min-height: 0; display: grid; grid-template-rows: auto minmax(0, 1fr) auto; border-left: 1px solid var(--cp-line); background: #f8fafc; }
.preview-heading { min-height: 74px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: clamp(16px, 2cqw, 22px); border-bottom: 1px solid var(--cp-line); background: var(--cp-panel); }
.preview-heading small { color: var(--cp-muted); }
.preview-heading h2 { margin: 3px 0 0; font-size: 18px; }
.preview-heading > span { padding: 4px 8px; border-radius: 6px; color: var(--cp-teal-dark); background: var(--cp-teal-soft); font-size: 11px; }
.paper-shell { min-height: 0; padding: clamp(14px, 2cqw, 24px); overflow: auto; }
.resume-paper { width: 100%; min-height: 760px; padding: clamp(24px, 4cqw, 44px); color: #162033; background: #fff; box-shadow: 0 12px 34px rgb(15 23 42 / 10%); }
.resume-paper :deep(h1) { margin: 0 0 18px; font-size: clamp(24px, 3cqw, 32px); }
.resume-paper :deep(h2) { margin: 24px 0 10px; padding-bottom: 7px; border-bottom: 1px solid #dbe4ec; color: var(--cp-teal-dark); font-size: 18px; }
.resume-paper :deep(h3) { margin: 16px 0 8px; font-size: 15px; }
.resume-paper :deep(p), .resume-paper :deep(li) { margin-top: 0; font-size: 13px; line-height: 1.8; }
.resume-paper :deep(ul) { padding-left: 20px; }
.resume-paper :deep(.preview-gap) { height: 7px; }
.preview-empty { display: grid; place-items: center; padding: 30px; color: var(--cp-muted); text-align: center; }
.preview-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; padding: 14px clamp(14px, 2cqw, 22px); border-top: 1px solid var(--cp-line); background: var(--cp-panel); }
.preview-actions button { min-height: 42px; border: 1px solid var(--cp-line); border-radius: 8px; color: var(--cp-text); background: #fff; cursor: pointer; }
.preview-actions button.primary { border-color: var(--cp-teal); color: #fff; background: var(--cp-teal); }
</style>
