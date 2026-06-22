<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import ResumeCard from '@/components/resumes/ResumeCard.vue'
import ResumeCreateDialog, { type ResumeCreateDraft } from '@/components/resumes/ResumeCreateDialog.vue'
import ResumePreview from '@/components/resumes/ResumePreview.vue'
import { activateResume, createResume, deleteResume, duplicateResume, listResumes } from '@/api/resumes'
import type { Resume } from '@/api/types'

type ResumeFilter = 'all' | 'base' | 'job_custom'

const router = useRouter()
const resumes = ref<Resume[]>([])
const selectedResumeId = ref<number | null>(null)
const query = ref('')
const typeFilter = ref<ResumeFilter>('all')
const loading = ref(false)
const operationResumeId = ref<number | null>(null)
const pageError = ref('')
const createDialogOpen = ref(false)
const creating = ref(false)
const createSource = ref<'manual' | 'imported'>('manual')
const createDraft = ref<ResumeCreateDraft>({ name: '', notes: '', content: '' })
const previewDrawerOpen = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

const sortedResumes = computed(() => [...resumes.value].sort((left, right) => {
  if (left.status === 'active' && right.status !== 'active') return -1
  if (right.status === 'active' && left.status !== 'active') return 1
  return timestamp(right.updated_at) - timestamp(left.updated_at) || right.id - left.id
}))

const filteredResumes = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  return sortedResumes.value.filter((resume) => {
    if (typeFilter.value !== 'all' && resume.resume_type !== typeFilter.value) return false
    if (!keyword) return true
    return [resume.name, resume.notes, resume.target_company, resume.target_job_title]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
      .includes(keyword)
  })
})

const selectedResume = computed(() => resumes.value.find((resume) => resume.id === selectedResumeId.value) || null)
const baseCount = computed(() => resumes.value.filter((resume) => resume.resume_type !== 'job_custom').length)
const customCount = computed(() => resumes.value.filter((resume) => resume.resume_type === 'job_custom').length)
const activeResume = computed(() => resumes.value.find((resume) => resume.status === 'active') || null)

onMounted(() => { void loadResumes() })

async function loadResumes() {
  loading.value = true
  pageError.value = ''
  try {
    const response = await listResumes()
    resumes.value = response.items
    const selectedStillExists = response.items.some((resume) => resume.id === selectedResumeId.value)
    if (!selectedStillExists) {
      selectedResumeId.value = response.items.find((resume) => resume.status === 'active')?.id
        ?? [...response.items].sort((left, right) => timestamp(right.updated_at) - timestamp(left.updated_at))[0]?.id
        ?? null
    }
  } catch (error) {
    pageError.value = errorMessage(error, '简历库加载失败')
  } finally {
    loading.value = false
  }
}

function selectResume(resume: Resume) {
  selectedResumeId.value = resume.id
}

function editResume(resume: Resume) {
  void router.push({ name: 'resume-editor', params: { resumeId: String(resume.id) } })
}

function openCreateDialog() {
  createSource.value = 'manual'
  createDraft.value = { name: '', notes: '', content: '# 姓名\n\n## 个人简介\n\n## 核心技能\n- ' }
  createDialogOpen.value = true
}

function openFilePicker() {
  fileInput.value?.click()
}

async function importMarkdown(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  if (!/\.(md|markdown)$/i.test(file.name)) {
    ElMessage.warning('请选择 .md 或 .markdown 文件')
    return
  }
  try {
    const content = await file.text()
    if (!content.trim()) {
      ElMessage.warning('Markdown 文件内容为空')
      return
    }
    createSource.value = 'imported'
    createDraft.value = {
      name: file.name.replace(/\.(md|markdown)$/i, ''),
      notes: '从本地 Markdown 文件导入',
      content,
    }
    createDialogOpen.value = true
  } catch (error) {
    ElMessage.error(errorMessage(error, 'Markdown 文件读取失败'))
  }
}

async function submitCreate(draft: ResumeCreateDraft) {
  const name = draft.name.trim()
  const content = draft.content.trim()
  if (!name) { ElMessage.warning('简历名称不能为空'); return }
  if (!content) { ElMessage.warning('简历内容不能为空'); return }
  creating.value = true
  try {
    const created = await createResume({
      name,
      notes: draft.notes.trim() || null,
      content,
      content_format: 'markdown',
      source: createSource.value,
    })
    createDialogOpen.value = false
    ElMessage.success('简历已创建')
    editResume(created)
  } catch (error) {
    ElMessage.error(errorMessage(error, '简历创建失败'))
  } finally {
    creating.value = false
  }
}

async function setActiveResume(resume: Resume) {
  operationResumeId.value = resume.id
  try {
    await activateResume(resume.id)
    selectedResumeId.value = resume.id
    await loadResumes()
    window.dispatchEvent(new CustomEvent('careerpilot:refresh-shell'))
    ElMessage.success(`已启用“${resume.name}”`)
  } catch (error) {
    ElMessage.error(errorMessage(error, '简历启用失败'))
  } finally {
    operationResumeId.value = null
  }
}

async function copyResume(resume: Resume) {
  let name: string
  try {
    const result = await ElMessageBox.prompt('新版本会保留正文、简历类型和目标岗位关系。', '复制为新版本', {
      inputValue: nextVersionName(resume),
      inputPlaceholder: '请输入新版本名称',
      confirmButtonText: '复制并编辑',
      cancelButtonText: '取消',
      inputValidator: (value) => Boolean(value.trim()) || '版本名称不能为空',
    })
    name = result.value.trim()
  } catch {
    return
  }
  operationResumeId.value = resume.id
  try {
    const duplicated = await duplicateResume(resume.id, { name })
    ElMessage.success('新版本已创建')
    editResume(duplicated)
  } catch (error) {
    ElMessage.error(errorMessage(error, '简历复制失败'))
  } finally {
    operationResumeId.value = null
  }
}

async function permanentlyDeleteResume(resume: Resume) {
  try {
    await ElMessageBox.prompt(
      `此操作会同时删除相关匹配和投递辅助记录。请输入“${resume.name}”确认。`,
      '永久删除简历',
      {
        inputPlaceholder: resume.name,
        confirmButtonText: '永久删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
        inputValidator: (value) => value === resume.name || '请输入完整简历名称',
      },
    )
  } catch {
    return
  }
  operationResumeId.value = resume.id
  try {
    const result = await deleteResume(resume.id)
    if (selectedResumeId.value === resume.id) selectedResumeId.value = null
    await loadResumes()
    ElMessage.success(`简历已删除，同时清理 ${result.deleted_match_count} 条匹配记录和 ${result.deleted_assist_count} 条投递辅助记录`)
  } catch (error) {
    ElMessage.error(errorMessage(error, '简历删除失败'))
  } finally {
    operationResumeId.value = null
  }
}

function nextVersionName(resume: Resume) {
  const rootName = resume.name.replace(/\s*·\s*v\d+$/i, '')
  const names = new Set(resumes.value.map((item) => item.name))
  let version = 2
  while (names.has(`${rootName} · v${version}`)) version += 1
  return `${rootName} · v${version}`
}

function timestamp(value?: string | null) {
  if (!value) return 0
  const parsed = new Date(value.replace(' ', 'T')).getTime()
  return Number.isNaN(parsed) ? 0 : parsed
}

function errorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback
}
</script>

<template>
  <section class="resume-library-page" data-test="resumes-page">
    <header class="page-heading">
      <div>
        <small>CareerPilot / 个人资产</small>
        <h1>简历库</h1>
        <p>管理基础简历与岗位定制版本</p>
      </div>
      <div class="heading-actions">
        <input ref="fileInput" data-test="resume-file-input" class="file-input" type="file" accept=".md,.markdown,text/markdown" @change="importMarkdown" />
        <button type="button" class="secondary-button" data-test="import-resume" @click="openFilePicker">导入简历</button>
        <button type="button" class="primary-button" data-test="new-resume" @click="openCreateDialog">＋ 新建简历</button>
      </div>
    </header>

    <section class="summary-strip" aria-label="简历统计">
      <div><span>全部</span><strong>{{ resumes.length }}</strong></div>
      <div><span>基础简历</span><strong>{{ baseCount }}</strong></div>
      <div><span>岗位定制</span><strong>{{ customCount }}</strong></div>
      <div class="active-summary"><span>当前启用</span><strong>{{ activeResume?.name || '尚未启用' }}</strong></div>
    </section>

    <el-alert v-if="pageError" class="page-error" type="error" :title="pageError" show-icon>
      <template #default><button type="button" @click="loadResumes">重试</button></template>
    </el-alert>

    <main class="library-workspace">
      <section class="library-manager">
        <div class="toolbar">
          <label class="search-field">
            <span aria-hidden="true">⌕</span>
            <input v-model="query" data-test="resume-search" type="search" placeholder="搜索简历名称或目标岗位" />
          </label>
          <nav class="filter-tabs" aria-label="简历类型筛选">
            <button type="button" data-test="filter-all" :class="{ active: typeFilter === 'all' }" @click="typeFilter = 'all'">全部</button>
            <button type="button" data-test="filter-base" :class="{ active: typeFilter === 'base' }" @click="typeFilter = 'base'">基础简历</button>
            <button type="button" data-test="filter-job_custom" :class="{ active: typeFilter === 'job_custom' }" @click="typeFilter = 'job_custom'">岗位定制</button>
          </nav>
          <button v-if="selectedResume" type="button" class="mobile-preview-button" @click="previewDrawerOpen = true">查看预览</button>
        </div>

        <div v-if="loading" class="loading-grid" aria-label="正在读取简历"><span v-for="index in 4" :key="index"></span></div>
        <div v-else-if="filteredResumes.length" class="resume-grid">
          <ResumeCard
            v-for="resume in filteredResumes"
            :key="resume.id"
            :resume="resume"
            :selected="selectedResumeId === resume.id"
            :busy="operationResumeId === resume.id"
            @select="selectResume"
            @edit="editResume"
            @activate="setActiveResume"
            @duplicate="copyResume"
            @delete="permanentlyDeleteResume"
          />
        </div>
        <div v-else class="empty-library">
          <strong>{{ resumes.length ? '没有符合条件的简历' : '简历库还是空的' }}</strong>
          <p>{{ resumes.length ? '调整搜索词或筛选条件后再试试。' : '新建一份 Markdown 简历，开始积累你的求职版本。' }}</p>
          <button v-if="!resumes.length" type="button" class="primary-button" @click="openCreateDialog">新建第一份简历</button>
        </div>
      </section>

      <aside class="inline-preview">
        <ResumePreview :resume="selectedResume" @edit="editResume" @duplicate="copyResume" />
      </aside>
    </main>

    <div v-if="previewDrawerOpen" class="preview-drawer-backdrop" @mousedown.self="previewDrawerOpen = false">
      <aside class="preview-drawer">
        <button class="drawer-close" type="button" aria-label="关闭预览" @click="previewDrawerOpen = false">×</button>
        <ResumePreview :resume="selectedResume" @edit="editResume" @duplicate="copyResume" />
      </aside>
    </div>

    <ResumeCreateDialog
      :open="createDialogOpen"
      :draft="createDraft"
      :saving="creating"
      @close="createDialogOpen = false"
      @submit="submitCreate"
    />
  </section>
</template>

<style scoped>
.resume-library-page { min-width: 0; min-height: 100%; display: grid; grid-template-rows: auto auto auto minmax(0, 1fr); overflow: hidden; color: var(--cp-text); background: var(--cp-bg); container-name: resume-library; container-type: inline-size; }
.page-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: clamp(14px, 2cqw, 24px); padding: clamp(18px, 2.6cqw, 30px); border-bottom: 1px solid var(--cp-line); background: var(--cp-panel); }
.page-heading small { color: var(--cp-muted); }
.page-heading h1 { margin: 4px 0 2px; font-size: clamp(26px, 3cqw, 36px); line-height: 1.2; }
.page-heading p { margin: 0; color: var(--cp-muted); }
.heading-actions { display: flex; flex-wrap: wrap; gap: 10px; }
.file-input { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
.primary-button, .secondary-button, .mobile-preview-button { min-height: 42px; padding: 0 16px; border: 1px solid var(--cp-line); border-radius: 8px; background: #fff; cursor: pointer; }
.primary-button { border-color: var(--cp-teal); color: #fff; background: var(--cp-teal); font-weight: 700; }
.secondary-button:hover, .mobile-preview-button:hover { border-color: var(--cp-teal); color: var(--cp-teal-dark); }
.summary-strip { display: grid; grid-template-columns: repeat(3, minmax(92px, 0.55fr)) minmax(180px, 1.35fr); margin: clamp(12px, 2cqw, 22px) clamp(18px, 2.6cqw, 30px) 0; border: 1px solid var(--cp-line); border-radius: 11px; background: var(--cp-panel); }
.summary-strip > div { min-width: 0; display: grid; gap: 4px; padding: clamp(12px, 1.7cqw, 18px); border-right: 1px solid var(--cp-line); }
.summary-strip > div:last-child { border-right: 0; }
.summary-strip span { color: var(--cp-muted); font-size: 12px; }
.summary-strip strong { overflow: hidden; font-size: clamp(16px, 1.8cqw, 20px); text-overflow: ellipsis; white-space: nowrap; }
.active-summary strong { color: var(--cp-teal-dark); font-size: 14px; }
.page-error { margin: 12px clamp(18px, 2.6cqw, 30px) 0; }
.page-error button { margin-left: 8px; border: 0; color: var(--cp-red); background: transparent; cursor: pointer; text-decoration: underline; }
.library-workspace { min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) clamp(460px, 43cqw, 680px); margin-top: clamp(12px, 1.8cqw, 20px); border-top: 1px solid var(--cp-line); background: var(--cp-panel); }
.library-manager { min-width: 0; min-height: 0; display: flex; flex-direction: column; padding: clamp(14px, 2.2cqw, 26px); overflow: auto; }
.toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: clamp(14px, 2cqw, 22px); }
.search-field { min-width: min(280px, 100%); flex: 1 1 320px; height: 42px; display: flex; align-items: center; gap: 8px; padding: 0 12px; border: 1px solid var(--cp-line); border-radius: 8px; background: var(--cp-panel-soft); }
.search-field:focus-within { border-color: var(--cp-teal); background: #fff; box-shadow: 0 0 0 3px rgb(15 159 154 / 10%); }
.search-field span { color: var(--cp-faint); font-size: 22px; }
.search-field input { min-width: 0; flex: 1; border: 0; outline: 0; color: var(--cp-text); background: transparent; }
.filter-tabs { display: flex; align-items: center; padding: 3px; border: 1px solid var(--cp-line); border-radius: 9px; background: var(--cp-panel-soft); }
.filter-tabs button { min-height: 34px; padding: 0 clamp(10px, 1.4cqw, 16px); border: 0; border-radius: 6px; color: var(--cp-muted); background: transparent; cursor: pointer; white-space: nowrap; }
.filter-tabs button.active { color: var(--cp-teal-dark); background: #fff; box-shadow: 0 1px 5px rgb(15 23 42 / 8%); }
.mobile-preview-button { display: none; margin-left: auto; }
.resume-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr)); align-items: start; gap: clamp(12px, 1.8cqw, 18px); }
.loading-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr)); gap: 16px; }
.loading-grid span { height: 230px; border-radius: 12px; background: linear-gradient(90deg, #eef2f6 25%, #f8fafc 50%, #eef2f6 75%); background-size: 200% 100%; animation: loading 1.2s infinite; }
.empty-library { min-height: 320px; display: grid; place-content: center; justify-items: center; gap: 10px; padding: 30px; color: var(--cp-muted); text-align: center; }
.empty-library strong { color: var(--cp-text); font-size: 20px; }
.empty-library p { margin: 0 0 8px; }
.inline-preview { min-width: 0; min-height: 0; position: sticky; top: 0; overflow: hidden; }
.preview-drawer-backdrop { position: fixed; inset: 0; z-index: 90; display: flex; justify-content: flex-end; background: rgb(15 23 42 / 45%); }
.preview-drawer { width: min(900px, 100%); height: 100%; position: relative; background: #fff; box-shadow: -18px 0 60px rgb(15 23 42 / 20%); }
.drawer-close { position: absolute; top: 14px; right: 14px; z-index: 2; width: 36px; height: 36px; border: 0; border-radius: 50%; color: var(--cp-muted); background: var(--cp-panel-soft); cursor: pointer; font-size: 22px; }
@container resume-library (max-width: 860px) { .library-workspace { grid-template-columns: minmax(0, 1fr); } .inline-preview { display: none; } .mobile-preview-button { display: inline-flex; align-items: center; } }
@container resume-library (max-width: 560px) { .summary-strip { grid-template-columns: 1fr 1fr; } .summary-strip > div:nth-child(2) { border-right: 0; } .summary-strip > div:nth-child(-n+2) { border-bottom: 1px solid var(--cp-line); } .toolbar { align-items: stretch; } .search-field { flex-basis: 100%; } .filter-tabs { width: 100%; overflow-x: auto; } .filter-tabs button { flex: 1; } .mobile-preview-button { width: 100%; justify-content: center; margin-left: 0; } .heading-actions { width: 100%; } .heading-actions button { flex: 1; } }
@keyframes loading { to { background-position: -200% 0; } }
</style>
