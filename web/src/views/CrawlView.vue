<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import {
  createCrawlTask,
  getCookieStatus,
  getCrawlTask,
  listCookieHistory,
  listCrawlTaskLogs,
  listCrawlTaskResults,
  listCrawlTasks,
  pauseCrawlTask,
  resumeCrawlTask,
  saveCookie,
  stopCrawlTask,
  validateCurrentCookie,
} from '@/api/crawl'
import type {
  CookieHistoryRecord,
  CookieStatus,
  CrawlResult,
  CrawlTask,
  CrawlTaskLog,
} from '@/api/crawl'

const route = useRoute()
const router = useRouter()
const cookieText = ref('')
const cookieStatus = ref<CookieStatus | null>(null)
const cookieHistory = ref<CookieHistoryRecord[]>([])
const tasks = ref<CrawlTask[]>([])
const selectedTask = ref<CrawlTask | null>(null)
const logs = ref<CrawlTaskLog[]>([])
const results = ref<CrawlResult[]>([])
const keyword = ref('Python 后端')
const city = ref('深圳')
const limit = ref(10)
const riskAcknowledged = ref(false)
const loading = ref(false)
const savingCookie = ref(false)
const validatingCookie = ref(false)
const errorMessage = ref('')
let pollTimer: number | undefined

const activeStatuses = new Set(['pending', 'running', 'pausing', 'paused', 'stopping'])
const taskActive = computed(() => selectedTask.value ? activeStatuses.has(selectedTask.value.status) : false)
const progress = computed(() => {
  const task = selectedTask.value
  if (!task) return 0
  if (['succeeded', 'failed', 'stopped'].includes(task.status)) return 100
  return Math.min(100, Math.round((task.processed_count / Math.max(1, task.limit)) * 100))
})
const canStart = computed(() => Boolean(cookieStatus.value?.ready && riskAcknowledged.value && !taskActive.value))
const statusLabel = computed(() => ({
  pending: '等待启动', running: '运行中', pausing: '正在暂停', paused: '已暂停',
  stopping: '正在停止', stopped: '已停止', succeeded: '已完成', failed: '失败',
}[selectedTask.value?.status || 'pending']))

onMounted(async () => {
  await loadInitialData()
  pollTimer = window.setInterval(() => void pollSelectedTask(), 1000)
})

onBeforeUnmount(() => window.clearInterval(pollTimer))

async function loadInitialData() {
  loading.value = true
  errorMessage.value = ''
  try {
    const [status, history, taskList] = await Promise.all([
      getCookieStatus(), listCookieHistory(), listCrawlTasks(),
    ])
    cookieStatus.value = status
    cookieHistory.value = history.items
    tasks.value = taskList.items
    const requestedId = Number(route.query.task || 0)
    const preferred = tasks.value.find((item) => item.id === requestedId)
      || tasks.value.find((item) => activeStatuses.has(item.status))
      || tasks.value[0]
    if (preferred) await selectTask(preferred)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '页面加载失败'
  } finally {
    loading.value = false
  }
}

async function refreshCookieData() {
  const [status, history] = await Promise.all([getCookieStatus(), listCookieHistory()])
  cookieStatus.value = status
  cookieHistory.value = history.items
}

async function handleSaveCookie() {
  if (!cookieText.value.trim()) return ElMessage.warning('请先粘贴 Cookie')
  savingCookie.value = true
  try {
    const result = await saveCookie(cookieText.value)
    if (result.validation_status === 'valid') {
      cookieText.value = ''
      ElMessage.success('Cookie 已验证并保存')
    } else {
      ElMessage.warning(result.validation_message || 'Cookie 未通过验证，旧 Cookie 未被覆盖')
    }
    await refreshCookieData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : 'Cookie 保存失败')
  } finally {
    savingCookie.value = false
  }
}

async function handleValidateCookie() {
  validatingCookie.value = true
  try {
    const result = await validateCurrentCookie()
    ElMessage[result.validation_status === 'valid' ? 'success' : 'warning'](
      result.validation_message || '验证完成',
    )
    await refreshCookieData()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '重新验证失败')
  } finally {
    validatingCookie.value = false
  }
}

async function handleCreateTask() {
  if (!canStart.value) return
  loading.value = true
  try {
    const task = await createCrawlTask({
      keyword: keyword.value.trim(), city: city.value.trim(), limit: limit.value,
      risk_acknowledged: riskAcknowledged.value,
    })
    tasks.value.unshift(task)
    await selectTask(task)
    ElMessage.success('抓取任务已启动')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '任务创建失败')
  } finally {
    loading.value = false
  }
}

async function selectTask(task: CrawlTask) {
  selectedTask.value = task
  logs.value = []
  results.value = []
  await router.replace({ query: { ...route.query, task: String(task.id) } })
  await refreshSelectedTask(true)
}

async function refreshSelectedTask(reset = false) {
  const taskId = selectedTask.value?.id
  if (!taskId) return
  const afterLog = reset ? 0 : (logs.value.at(-1)?.id || 0)
  const afterResult = reset ? 0 : (results.value.at(-1)?.id || 0)
  const [task, newLogs, newResults] = await Promise.all([
    getCrawlTask(taskId), listCrawlTaskLogs(taskId, afterLog), listCrawlTaskResults(taskId, afterResult),
  ])
  selectedTask.value = task
  if (reset) {
    logs.value = newLogs.items
    results.value = newResults.items
  } else {
    logs.value.push(...newLogs.items)
    results.value.push(...newResults.items)
  }
  const index = tasks.value.findIndex((item) => item.id === task.id)
  if (index >= 0) tasks.value[index] = task
}

async function pollSelectedTask() {
  if (!selectedTask.value || !taskActive.value) return
  try { await refreshSelectedTask() } catch { /* 下一轮自动重试 */ }
}

async function handleControl(action: 'pause' | 'resume' | 'stop') {
  if (!selectedTask.value) return
  try {
    const handlers = { pause: pauseCrawlTask, resume: resumeCrawlTask, stop: stopCrawlTask }
    selectedTask.value = await handlers[action](selectedTask.value.id)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '任务控制失败')
  }
}

function openJob(result: CrawlResult) {
  if (result.job_id) void router.push({ name: 'jobs', query: { jobId: String(result.job_id), view: 'all' } })
}

function formatDate(value?: string | null) {
  return value || '—'
}
</script>

<template>
  <section class="crawl-page" v-loading="loading">
    <header class="page-heading">
      <div><h1>数据抓取</h1><p>低频采集 BOSS 岗位，任务状态和结果会持久保存。</p></div>
      <el-tag :type="cookieStatus?.ready ? 'success' : 'warning'">
        {{ cookieStatus?.ready ? '登录已就绪' : 'Cookie 未就绪' }}
      </el-tag>
    </header>
    <el-alert v-if="errorMessage" class="page-alert" type="error" :title="errorMessage" show-icon />

    <main class="console-grid">
      <aside class="left-stack">
        <article class="panel cookie-panel">
          <div class="panel-title"><h2>Cookie 管理</h2><el-tag size="small">{{ cookieStatus?.storage_source || '未配置' }}</el-tag></div>
          <p class="hint">支持浏览器导出的 JSON 数组或 Cookie 请求头字符串。保存前会打开 BOSS 验证真实登录态。</p>
          <el-input v-model="cookieText" type="textarea" :rows="5" resize="vertical" show-password placeholder="粘贴 Cookie，保存后输入框会清空" />
          <div class="button-row">
            <el-button type="primary" :loading="savingCookie" @click="handleSaveCookie">验证并保存</el-button>
            <el-button :loading="validatingCookie" :disabled="!cookieStatus?.configured" @click="handleValidateCookie">重新验证</el-button>
          </div>
          <dl class="status-list">
            <div><dt>状态</dt><dd>{{ cookieStatus?.message || '等待检查' }}</dd></div>
            <div><dt>确认登录时间</dt><dd>{{ formatDate(cookieStatus?.login_confirmed_at) }}</dd></div>
            <div><dt>Cookie 数量</dt><dd>{{ cookieStatus?.cookie_count || 0 }}</dd></div>
          </dl>
          <details class="history-box">
            <summary>最近验证历史（{{ cookieHistory.length }}）</summary>
            <div v-for="item in cookieHistory" :key="item.id || item.cookie_fingerprint" class="history-row">
              <span class="history-time">{{ formatDate(item.last_validated_at || item.submitted_at) }}</span>
              <el-tag size="small" :type="item.validation_status === 'valid' ? 'success' : 'danger'">{{ item.validation_status }}</el-tag>
              <small>{{ item.storage_source }} · {{ item.cookie_fingerprint?.slice(0, 10) || '无指纹' }}</small>
              <p v-if="item.validation_status !== 'valid' && item.validation_message">{{ item.validation_message }}</p>
            </div>
          </details>
        </article>

        <article class="panel">
          <div class="panel-title"><h2>抓取配置</h2></div>
          <el-form label-position="top">
            <el-form-item label="关键词"><el-input v-model="keyword" maxlength="100" /></el-form-item>
            <div class="field-grid">
              <el-form-item label="城市"><el-input v-model="city" maxlength="30" /></el-form-item>
              <el-form-item label="岗位数量"><el-input-number v-model="limit" :min="1" :max="30" /></el-form-item>
            </div>
            <el-checkbox v-model="riskAcknowledged">我已确认登录状态并同意低频抓取</el-checkbox>
            <el-button class="start-button" type="primary" :disabled="!canStart" @click="handleCreateTask">开始抓取</el-button>
          </el-form>
        </article>

        <article class="panel recent-panel">
          <div class="panel-title"><h2>最近任务</h2><span>{{ tasks.length }} 条</span></div>
          <button v-for="task in tasks" :key="task.id" class="task-row" :class="{ active: selectedTask?.id === task.id }" @click="selectTask(task)">
            <span><strong>{{ task.keyword }}</strong><small>{{ task.city }} · {{ task.created_at }}</small></span>
            <el-tag size="small">{{ task.status }}</el-tag>
          </button>
          <el-empty v-if="!tasks.length" :image-size="54" description="暂无任务" />
        </article>
      </aside>

      <section class="right-stack">
        <article class="panel task-panel">
          <div class="panel-title">
            <div><h2>当前任务</h2><p v-if="selectedTask">{{ selectedTask.city }} · {{ selectedTask.keyword }}</p></div>
            <el-tag v-if="selectedTask" :type="selectedTask.status === 'failed' ? 'danger' : selectedTask.status === 'succeeded' ? 'success' : ''">{{ statusLabel }}</el-tag>
          </div>
          <template v-if="selectedTask">
            <div class="progress-label"><span>进度</span><strong>{{ progress }}%</strong></div>
            <el-progress :percentage="progress" :stroke-width="10" :show-text="false" />
            <p class="current-job">正在处理：{{ selectedTask.current_job_title || '准备浏览器与搜索页面' }}</p>
            <div class="stats-grid">
              <div><span>已处理</span><strong>{{ selectedTask.processed_count }}</strong></div>
              <div><span>新增</span><strong>{{ selectedTask.inserted_count }}</strong></div>
              <div><span>重复</span><strong>{{ selectedTask.duplicate_count }}</strong></div>
              <div><span>跳过</span><strong>{{ selectedTask.skipped_count }}</strong></div>
            </div>
            <el-alert v-if="selectedTask.error_message" type="error" :title="selectedTask.error_message" show-icon />
            <div class="control-row">
              <el-button v-if="selectedTask.status === 'running'" @click="handleControl('pause')">暂停</el-button>
              <el-button v-if="selectedTask.status === 'paused'" type="primary" @click="handleControl('resume')">继续</el-button>
              <el-button v-if="taskActive" type="danger" plain :disabled="selectedTask.status === 'stopping'" @click="handleControl('stop')">停止</el-button>
            </div>
          </template>
          <el-empty v-else description="创建任务后在这里查看进度" />
        </article>

        <article class="log-panel">
          <div class="log-heading"><h2>实时日志</h2><span>{{ logs.length }} 条</span></div>
          <div class="log-scroll">
            <p v-for="log in logs" :key="log.id" :class="`log-${log.level}`"><time>[{{ log.created_at }}]</time> {{ log.message }}</p>
            <p v-if="!logs.length" class="log-empty">[ready] 等待抓取任务</p>
          </div>
        </article>
      </section>
    </main>

    <article class="panel results-panel">
      <div class="panel-title"><h2>本次抓取结果</h2><span>{{ results.length }} 条</span></div>
      <el-table :data="results" empty-text="暂无抓取结果" @row-click="openJob">
        <el-table-column prop="title" label="职位" min-width="210" />
        <el-table-column prop="company" label="公司" min-width="180" />
        <el-table-column prop="salary" label="薪资" width="130" />
        <el-table-column prop="city" label="城市" width="110" />
        <el-table-column label="处理结果" width="120">
          <template #default="scope"><el-tag :type="scope.row.outcome === 'inserted' ? 'success' : scope.row.outcome === 'skipped' ? 'danger' : 'info'">{{ scope.row.outcome }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170" />
      </el-table>
    </article>
  </section>
</template>

<style scoped>
.crawl-page { min-height: 100%; padding: 22px; background: var(--cp-bg); }
.page-heading, .panel-title, .button-row, .control-row, .progress-label, .log-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.page-heading { margin-bottom: 16px; }
.page-heading h1, .panel-title h2, .log-heading h2 { margin: 0; color: var(--cp-text); }
.page-heading h1 { font-size: 24px; }
.page-heading p, .panel-title p { margin: 5px 0 0; color: var(--cp-muted); }
.page-alert { margin-bottom: 14px; }
.console-grid { display: grid; grid-template-columns: minmax(320px, 0.78fr) minmax(520px, 1.65fr); gap: 16px; }
.left-stack, .right-stack { display: grid; align-content: start; gap: 16px; min-width: 0; }
.panel { padding: 18px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel); box-shadow: 0 5px 18px rgb(15 23 42 / 4%); }
.panel-title { margin-bottom: 15px; }
.panel-title h2, .log-heading h2 { font-size: 17px; }
.panel-title > span { color: var(--cp-muted); font-size: 12px; }
.hint { margin: -4px 0 12px; color: var(--cp-muted); font-size: 12px; line-height: 1.6; }
.button-row { justify-content: flex-start; margin-top: 12px; }
.status-list { display: grid; gap: 8px; margin: 14px 0 0; font-size: 13px; }
.status-list div { display: grid; grid-template-columns: 92px 1fr; gap: 8px; }
.status-list dt { color: var(--cp-muted); }.status-list dd { margin: 0; color: var(--cp-text); }
.history-box { margin-top: 12px; border-top: 1px solid var(--cp-line); padding-top: 10px; }
.history-box summary { color: var(--cp-teal-dark); cursor: pointer; font-size: 13px; }
.history-row { display: grid; grid-template-columns: 1fr auto 120px; gap: 8px; align-items: center; padding-top: 9px; color: var(--cp-muted); font-size: 12px; }
.history-row p { grid-column: 1 / -1; margin: -2px 0 2px; color: var(--el-color-danger); overflow-wrap: anywhere; }
.field-grid { display: grid; grid-template-columns: 1fr 150px; gap: 12px; }
.start-button { width: 100%; margin-top: 14px; }
.recent-panel { padding-bottom: 10px; }
.task-row { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 11px 8px; border: 0; border-top: 1px solid var(--cp-line); text-align: left; color: var(--cp-text); background: transparent; cursor: pointer; }
.task-row.active { margin-inline: -8px; width: calc(100% + 16px); padding-inline: 16px; background: var(--cp-teal-soft); }
.task-row span:first-child { min-width: 0; display: grid; gap: 4px; }.task-row small { color: var(--cp-muted); }
.progress-label { margin-bottom: 7px; color: var(--cp-muted); font-size: 13px; }.progress-label strong { color: var(--cp-teal-dark); }
.current-job { margin: 14px 0; color: var(--cp-text); }
.stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 14px 0; }
.stats-grid div { display: grid; gap: 6px; padding: 14px; border: 1px solid var(--cp-line); border-radius: 7px; background: var(--cp-panel-soft); }
.stats-grid span { color: var(--cp-muted); font-size: 12px; }.stats-grid strong { color: var(--cp-text); font-size: 24px; }
.control-row { justify-content: flex-end; margin-top: 16px; }
.log-panel { overflow: hidden; border-radius: var(--cp-radius); color: #dbeafe; background: #061d33; }
.log-heading { padding: 13px 16px; border-bottom: 1px solid rgb(255 255 255 / 10%); }.log-heading h2 { color: #fff; }.log-heading span { color: #91a6bb; font-size: 12px; }
.log-scroll { height: 260px; overflow: auto; padding: 12px 16px; font: 12px/1.7 ui-monospace, SFMono-Regular, Consolas, monospace; }
.log-scroll p { margin: 0 0 4px; overflow-wrap: anywhere; }.log-scroll time { color: #7dd3fc; }.log-warning { color: #fdba74; }.log-error { color: #fca5a5; }.log-empty { color: #7f94a9; }
.results-panel { margin-top: 16px; }.results-panel :deep(.el-table__row) { cursor: pointer; }
@media (max-width: 1050px) { .console-grid { grid-template-columns: 1fr; }.left-stack { grid-template-columns: repeat(2, minmax(0, 1fr)); }.cookie-panel, .recent-panel { grid-column: 1 / -1; } }
@media (max-width: 680px) { .crawl-page { padding: 12px; }.left-stack { grid-template-columns: 1fr; }.cookie-panel, .recent-panel { grid-column: auto; }.field-grid, .stats-grid { grid-template-columns: 1fr 1fr; }.page-heading { align-items: flex-start; }.button-row { align-items: stretch; flex-direction: column; }.button-row .el-button { margin: 0; } }
</style>
