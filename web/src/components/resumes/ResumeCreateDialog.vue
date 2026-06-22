<script setup lang="ts">
import { reactive, watch } from 'vue'

export interface ResumeCreateDraft {
  name: string
  notes: string
  content: string
}

const props = defineProps<{
  open: boolean
  draft: ResumeCreateDraft
  saving: boolean
}>()

const emit = defineEmits<{
  close: []
  submit: [draft: ResumeCreateDraft]
}>()

const form = reactive<ResumeCreateDraft>({ name: '', notes: '', content: '' })

watch(
  () => props.draft,
  (draft) => Object.assign(form, draft),
  { immediate: true, deep: true },
)
</script>

<template>
  <div v-if="open" class="dialog-backdrop" role="presentation" @mousedown.self="emit('close')">
    <section class="create-dialog" role="dialog" aria-modal="true" aria-labelledby="create-resume-title">
      <header>
        <div>
          <small>Markdown 基础简历</small>
          <h2 id="create-resume-title">新建简历</h2>
        </div>
        <button type="button" aria-label="关闭" @click="emit('close')">×</button>
      </header>
      <form @submit.prevent="emit('submit', { ...form })">
        <label>
          <span>简历名称</span>
          <input v-model="form.name" data-test="create-name" type="text" placeholder="例如：前端开发主简历" autofocus />
        </label>
        <label>
          <span>备注</span>
          <input v-model="form.notes" data-test="create-notes" type="text" placeholder="例如：面向深圳前端岗位" />
        </label>
        <label class="content-field">
          <span>Markdown 正文</span>
          <textarea v-model="form.content" data-test="create-content" placeholder="# 姓名&#10;&#10;## 核心技能"></textarea>
        </label>
        <footer>
          <button type="button" @click="emit('close')">取消</button>
          <button data-test="create-submit" class="primary" type="submit" :disabled="saving">{{ saving ? '正在创建…' : '创建并编辑' }}</button>
        </footer>
      </form>
    </section>
  </div>
</template>

<style scoped>
.dialog-backdrop { position: fixed; inset: 0; z-index: 100; display: grid; place-items: center; padding: clamp(12px, 3vw, 32px); background: rgb(15 23 42 / 48%); }
.create-dialog { width: min(680px, 100%); max-height: min(760px, calc(100vh - 24px)); display: grid; grid-template-rows: auto minmax(0, 1fr); overflow: hidden; border-radius: 14px; background: #fff; box-shadow: 0 28px 80px rgb(15 23 42 / 25%); }
.create-dialog > header { display: flex; align-items: center; justify-content: space-between; padding: 20px 22px; border-bottom: 1px solid var(--cp-line); }
.create-dialog small { color: var(--cp-muted); }
.create-dialog h2 { margin: 3px 0 0; font-size: 22px; }
.create-dialog header button { width: 36px; height: 36px; border: 0; border-radius: 8px; color: var(--cp-muted); background: var(--cp-panel-soft); cursor: pointer; font-size: 24px; }
.create-dialog form { min-height: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 20px 22px; overflow: auto; }
.create-dialog label { display: grid; gap: 7px; color: var(--cp-text); font-size: 13px; font-weight: 700; }
.create-dialog input, .create-dialog textarea { width: 100%; border: 1px solid var(--cp-line); border-radius: 8px; outline: 0; color: var(--cp-text); background: var(--cp-panel-soft); font-weight: 400; }
.create-dialog input { height: 42px; padding: 0 12px; }
.create-dialog textarea { min-height: 300px; padding: 13px; resize: vertical; line-height: 1.7; font-family: Consolas, 'Microsoft YaHei', monospace; }
.create-dialog input:focus, .create-dialog textarea:focus { border-color: var(--cp-teal); box-shadow: 0 0 0 3px rgb(15 159 154 / 10%); }
.content-field, .create-dialog footer { grid-column: 1 / -1; }
.create-dialog footer { display: flex; justify-content: flex-end; gap: 10px; padding-top: 4px; }
.create-dialog footer button { min-height: 40px; padding: 0 18px; border: 1px solid var(--cp-line); border-radius: 8px; background: #fff; cursor: pointer; }
.create-dialog footer .primary { border-color: var(--cp-teal); color: #fff; background: var(--cp-teal); }
.create-dialog footer button:disabled { cursor: wait; opacity: 0.65; }
@media (max-width: 560px) { .create-dialog form { grid-template-columns: 1fr; } .content-field, .create-dialog footer { grid-column: 1; } }
</style>
