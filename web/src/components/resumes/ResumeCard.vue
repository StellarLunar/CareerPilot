<script setup lang="ts">
import { computed } from 'vue'

import type { Resume } from '@/api/types'

const props = defineProps<{
  resume: Resume
  selected: boolean
  busy: boolean
}>()

const emit = defineEmits<{
  select: [resume: Resume]
  edit: [resume: Resume]
  activate: [resume: Resume]
  duplicate: [resume: Resume]
  delete: [resume: Resume]
}>()

const isActive = computed(() => props.resume.status === 'active')
const isCustom = computed(() => props.resume.resume_type === 'job_custom')
const excerpt = computed(() => props.resume.content.replace(/[#*_`>-]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 100))

function formatDate(value?: string | null) {
  return value ? value.replace('T', ' ').slice(0, 16) : '时间未知'
}
</script>

<template>
  <article
    class="resume-card"
    :class="{ selected, active: isActive }"
    data-test="resume-card"
    :data-resume-id="resume.id"
    @click="emit('select', resume)"
  >
    <header class="card-header">
      <span class="document-mark" :class="{ custom: isCustom }">{{ isCustom ? '岗' : '简' }}</span>
      <div class="card-title">
        <h2>{{ resume.name }}</h2>
        <div class="tag-row">
          <span :class="isCustom ? 'tag custom' : 'tag base'">{{ isCustom ? '岗位定制' : '基础简历' }}</span>
          <span v-if="isActive" class="tag active-tag">当前启用</span>
        </div>
      </div>
    </header>

    <div v-if="isCustom && (resume.target_company || resume.target_job_title)" class="target-job">
      <strong>{{ resume.target_company || '未知公司' }}</strong>
      <span>{{ resume.target_job_title || '目标岗位' }}</span>
    </div>

    <p class="excerpt">{{ excerpt || '暂无简历正文' }}</p>
    <div class="card-meta">
      <span>更新于 {{ formatDate(resume.updated_at) }}</span>
      <span v-if="resume.notes">{{ resume.notes }}</span>
    </div>

    <footer class="card-actions" @click.stop>
      <button type="button" :data-test="`edit-${resume.id}`" @click="emit('edit', resume)">编辑</button>
      <button
        type="button"
        :disabled="isActive || busy"
        :data-test="`activate-${resume.id}`"
        @click="emit('activate', resume)"
      >{{ isActive ? '已启用' : '设为启用' }}</button>
      <details class="more-actions">
        <summary aria-label="更多操作">•••</summary>
        <div class="action-menu">
          <button type="button" :disabled="busy" :data-test="`duplicate-${resume.id}`" @click="emit('duplicate', resume)">复制为新版本</button>
          <button type="button" class="danger" :disabled="busy || isActive" :data-test="`delete-${resume.id}`" @click="emit('delete', resume)">永久删除</button>
        </div>
      </details>
    </footer>
  </article>
</template>

<style scoped>
.resume-card { min-width: 0; display: grid; gap: 14px; padding: clamp(16px, 2cqw, 20px); border: 1px solid var(--cp-line); border-radius: 12px; background: var(--cp-panel); box-shadow: 0 8px 24px rgb(15 23 42 / 4%); transition: border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease; cursor: pointer; }
.resume-card:hover { border-color: #9fd8d4; box-shadow: 0 12px 30px rgb(15 23 42 / 8%); transform: translateY(-1px); }
.resume-card.selected { border-color: var(--cp-teal); box-shadow: 0 0 0 2px rgb(15 159 154 / 10%); }
.card-header { display: flex; align-items: flex-start; gap: 12px; }
.document-mark { width: 42px; height: 42px; flex: 0 0 auto; display: grid; place-items: center; border-radius: 10px; color: var(--cp-teal-dark); background: var(--cp-teal-soft); font-weight: 800; }
.document-mark.custom { color: var(--cp-blue); background: var(--cp-blue-soft); }
.card-title { min-width: 0; display: grid; gap: 8px; }
.card-title h2 { margin: 0; overflow: hidden; color: var(--cp-text); font-size: clamp(16px, 1.5cqw, 19px); line-height: 1.35; text-overflow: ellipsis; white-space: nowrap; }
.tag-row { display: flex; flex-wrap: wrap; gap: 6px; }
.tag { padding: 3px 8px; border-radius: 999px; font-size: 12px; }
.tag.base { color: var(--cp-green); background: var(--cp-green-soft); }
.tag.custom { color: var(--cp-blue); background: var(--cp-blue-soft); }
.active-tag { color: var(--cp-teal-dark); background: var(--cp-teal-soft); }
.target-job { display: flex; flex-wrap: wrap; gap: 8px; color: var(--cp-muted); font-size: 13px; }
.target-job strong { color: var(--cp-blue); }
.excerpt { min-height: 44px; margin: 0; color: var(--cp-muted); font-size: 13px; line-height: 1.7; }
.card-meta { min-width: 0; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; color: var(--cp-faint); font-size: 12px; }
.card-meta span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.card-actions { display: flex; align-items: center; gap: 8px; padding-top: 12px; border-top: 1px solid var(--cp-line); }
.card-actions button, summary { min-height: 34px; padding: 0 10px; border: 0; border-radius: 7px; color: var(--cp-muted); background: transparent; cursor: pointer; }
.card-actions button:hover, summary:hover { color: var(--cp-teal-dark); background: var(--cp-teal-soft); }
.card-actions button:disabled { cursor: not-allowed; opacity: 0.55; }
.more-actions { position: relative; margin-left: auto; }
.more-actions summary { display: grid; place-items: center; list-style: none; }
.more-actions summary::-webkit-details-marker { display: none; }
.action-menu { position: absolute; right: 0; bottom: 38px; z-index: 8; width: 150px; display: grid; gap: 4px; padding: 6px; border: 1px solid var(--cp-line); border-radius: 9px; background: #fff; box-shadow: var(--cp-shadow); }
.action-menu button { text-align: left; }
.action-menu .danger { color: var(--cp-red); }
</style>
