<script setup lang="ts"> // 使用 Vue 3 setup 语法并启用 TypeScript
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue' // 导入响应式、计算属性和生命周期能力
import { useRoute, useRouter } from 'vue-router' // 导入当前路由和路由控制能力
import { ElMessage } from 'element-plus' // 导入消息提示组件
import { Bell, Briefcase, CircleCheck, Close, DataBoard, Document, Download, Promotion, QuestionFilled, Refresh, Search, Setting, Star, Tickets, Upload } from '@element-plus/icons-vue' // 导入页面使用的 Element Plus 图标
import { listJobs } from '@/api/jobs' // 导入岗位列表接口
import { getAiConfig } from '@/api/ai' // 导入 AI 配置接口
import { getActiveResume } from '@/api/resumes' // 导入当前启用简历接口
import type { Job } from '@/api/types' // 导入岗位类型

type JobView = 'all' | 'passed' | 'liked' | 'applied' | 'rejected' | 'ai' // 定义岗位视图类型

const route = useRoute() // 获取当前路由
const router = useRouter() // 获取路由控制器
const shellJobs = ref<Job[]>([]) // 保存用于左侧统计和导出的岗位
const activeResumeName = ref('未启用简历') // 保存当前启用简历名称
const aiReady = ref(false) // 保存 AI 是否就绪
const refreshing = ref(false) // 控制刷新按钮加载状态
const sidebarStorageKey = 'careerpilot:sidebar-collapsed' // 定义侧栏折叠状态的本地存储键
const sidebarCollapsed = ref(typeof window !== 'undefined' && window.localStorage.getItem(sidebarStorageKey) === 'true') // 恢复用户上次选择的侧栏状态
const keyword = ref('') // 保存关键词筛选值
const city = ref('') // 保存城市筛选值
const experience = ref('') // 保存经验筛选值
const education = ref('') // 保存学历筛选值
const salary = ref('') // 保存薪资筛选值

const isJobsPage = computed(() => route.name === 'jobs') // 判断当前是否岗位工作台
const isStandalonePage = computed(() => route.meta.standalone === true) // 判断当前页面是否需要独立布局
const currentView = computed<JobView>(() => { // 计算当前岗位视图
  const value = String(route.query.view || 'passed') // 读取路由中的视图参数
  const allowedViews: JobView[] = ['all', 'passed', 'liked', 'applied', 'rejected', 'ai'] // 定义合法视图集合
  return allowedViews.includes(value as JobView) ? value as JobView : 'passed' // 返回合法视图或默认已通过
}) // 当前岗位视图计算结束
const cityOptions = computed(() => uniqueJobValues('city')) // 计算城市选项
const experienceOptions = computed(() => uniqueJobValues('experience')) // 计算经验选项
const educationOptions = computed(() => uniqueJobValues('education')) // 计算学历选项
const jobStats = computed(() => ({ // 计算左侧岗位统计
  all: shellJobs.value.length, // 统计全部岗位
  passed: shellJobs.value.filter((job) => job.filter_status === 'passed').length, // 统计规则通过岗位
  liked: shellJobs.value.filter((job) => job.review_status === 'liked').length, // 统计喜欢岗位
  applied: shellJobs.value.filter((job) => Boolean(job.application_status && job.application_status !== 'not_applied')).length, // 统计已进入投递流程岗位
  rejected: shellJobs.value.filter((job) => job.application_status === 'rejected').length, // 统计被拒岗位
  ai: shellJobs.value.filter((job) => job.latest_ai_score !== null && job.latest_ai_score !== undefined).length, // 统计已有 AI 评估岗位
})) // 左侧岗位统计结束

const jobViews: Array<{ label: string; value: JobView; icon: typeof Briefcase }> = [ // 定义左侧求职视图
  { label: '全部职位', value: 'all', icon: Briefcase }, // 全部职位入口
  { label: '已通过', value: 'passed', icon: CircleCheck }, // 已通过入口
  { label: '我喜欢的', value: 'liked', icon: Star }, // 喜欢岗位入口
  { label: '已投递', value: 'applied', icon: Promotion }, // 已投递入口
  { label: '被拒绝', value: 'rejected', icon: Close }, // 被拒岗位入口
  { label: 'AI 评估', value: 'ai', icon: Tickets }, // AI 评估入口
] // 左侧求职视图结束

onMounted(() => { // 页面壳层挂载后执行
  void loadShellData() // 加载简历、AI 和岗位统计数据
  window.addEventListener('careerpilot:refresh-shell', refreshShellData) // 监听简历库触发的壳层刷新事件
}) // 页面壳层挂载逻辑结束

onBeforeUnmount(() => { // 页面壳层卸载前执行
  window.removeEventListener('careerpilot:refresh-shell', refreshShellData) // 移除壳层刷新监听
}) // 页面壳层卸载逻辑结束

watch(() => route.query, () => { // 监听路由筛选参数变化
  keyword.value = String(route.query.q || '') // 同步关键词参数
  city.value = String(route.query.city || '') // 同步城市参数
  experience.value = String(route.query.exp || '') // 同步经验参数
  education.value = String(route.query.edu || '') // 同步学历参数
  salary.value = String(route.query.salary || '') // 同步薪资参数
}, { immediate: true }) // 首次加载时立即同步筛选值

async function loadShellData() { // 定义壳层数据加载函数
  const [jobsResult, resumeResult, aiResult] = await Promise.allSettled([listJobs({ limit: 500 }), getActiveResume(), getAiConfig()]) // 并行调用三个本地接口
  if (jobsResult.status === 'fulfilled') shellJobs.value = jobsResult.value.items // 保存岗位统计数据
  activeResumeName.value = resumeResult.status === 'fulfilled' ? resumeResult.value.name : '未启用简历' // 保存当前简历名称或空状态
  if (aiResult.status === 'fulfilled') aiReady.value = aiResult.value.ready // 保存 AI 就绪状态
} // 壳层数据加载函数结束

function refreshShellData() { // 定义外部壳层刷新事件处理函数
  void loadShellData() // 重新读取当前启用简历和全局摘要
} // 外部壳层刷新事件处理结束

function toggleSidebar() { // 定义侧栏折叠切换函数
  sidebarCollapsed.value = !sidebarCollapsed.value // 切换侧栏显示状态
  window.localStorage.setItem(sidebarStorageKey, String(sidebarCollapsed.value)) // 保存用户的侧栏偏好
} // 侧栏折叠切换函数结束

async function refreshData() { // 定义刷新数据函数
  refreshing.value = true // 开启刷新加载状态
  try { // 开始刷新流程
    await loadShellData() // 重新读取壳层数据
    window.dispatchEvent(new CustomEvent('careerpilot:refresh-jobs')) // 通知岗位工作台重新请求岗位
    ElMessage.success('数据已刷新') // 提示刷新成功
  } finally { // 无论成功失败都执行
    refreshing.value = false // 关闭刷新加载状态
  } // 刷新流程结束
} // 刷新数据函数结束

function uniqueJobValues(field: 'city' | 'experience' | 'education') { // 定义岗位字段去重函数
  return [...new Set(shellJobs.value.map((job) => job[field]).filter((value): value is string => Boolean(value)))].sort() // 过滤空值、去重并排序
} // 岗位字段去重函数结束

function jobViewLink(view: JobView) { // 定义岗位视图链接函数
  return { name: 'jobs', query: { ...route.query, view } } // 保留筛选条件并切换岗位视图
} // 岗位视图链接函数结束

function viewCount(view: JobView) { // 定义读取视图数量函数
  return jobStats.value[view] // 返回对应视图统计数量
} // 读取视图数量函数结束

function applyFilters() { // 定义应用筛选函数
  const query: Record<string, string> = { view: currentView.value } // 创建新的岗位查询参数
  if (keyword.value.trim()) query.q = keyword.value.trim() // 写入关键词参数
  if (city.value) query.city = city.value // 写入城市参数
  if (experience.value) query.exp = experience.value // 写入经验参数
  if (education.value) query.edu = education.value // 写入学历参数
  if (salary.value) query.salary = salary.value // 写入薪资参数
  void router.push({ name: 'jobs', query }) // 跳转岗位工作台并应用筛选
} // 应用筛选函数结束

function clearFilters() { // 定义清空筛选函数
  keyword.value = '' // 清空关键词
  city.value = '' // 清空城市
  experience.value = '' // 清空经验
  education.value = '' // 清空学历
  salary.value = '' // 清空薪资
  void router.push({ name: 'jobs', query: { view: currentView.value } }) // 保留岗位视图并清空其他条件
} // 清空筛选函数结束

function escapeCsv(value: unknown) { // 定义 CSV 单元格转义函数
  return `"${String(value ?? '').replace(/"/g, '""')}"` // 包裹双引号并转义内部双引号
} // CSV 单元格转义函数结束

function exportJobs() { // 定义导出岗位函数
  if (shellJobs.value.length === 0) { // 判断是否有可导出岗位
    ElMessage.warning('当前没有可导出的岗位数据') // 提示没有数据
    return // 结束导出流程
  } // 无数据判断结束
  const headers = ['id', 'title', 'company', 'salary', 'city', 'experience', 'education', 'company_size', 'industry', 'filter_status', 'review_status', 'application_status', 'job_url'] // 定义 CSV 表头
  const rows = shellJobs.value.map((job) => headers.map((header) => escapeCsv(job[header as keyof Job])).join(',')) // 把岗位转换为 CSV 数据行
  const csv = `\ufeff${headers.join(',')}\r\n${rows.join('\r\n')}` // 组合带 UTF-8 BOM 的 CSV 文本
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })) // 创建临时下载地址
  const link = document.createElement('a') // 创建下载链接
  link.href = url // 设置下载地址
  link.download = 'careerpilot_jobs.csv' // 设置下载文件名
  link.click() // 触发浏览器下载
  URL.revokeObjectURL(url) // 释放临时下载地址
} // 导出岗位函数结束
</script> <!-- 脚本区域结束 -->

<template> <!-- 模板区域开始 -->
  <RouterView v-if="isStandalonePage" /> <!-- 独立页面直接渲染，不显示全局顶栏和侧栏 -->
  <div v-else class="app-layout"> <!-- 应用整体布局容器 -->
    <header class="topbar"> <!-- 顶部栏 -->
      <RouterLink class="brand" to="/"> <!-- 品牌首页链接 -->
        <span class="brand-mark">C</span> <!-- 品牌图形标记 -->
        <span>CareerPilot</span> <!-- 品牌名称 -->
      </RouterLink> <!-- 品牌首页链接结束 -->
      <RouterLink class="resume-chip" to="/resumes"> <!-- 当前简历入口 -->
        <el-icon><Document /></el-icon> <!-- 简历图标 -->
        <span class="resume-copy"> <!-- 简历名称容器 -->
          <small>我的简历</small> <!-- 简历区域标签 -->
          <strong>{{ activeResumeName }}</strong> <!-- 当前简历名称 -->
        </span> <!-- 简历名称容器结束 -->
      </RouterLink> <!-- 当前简历入口结束 -->
      <RouterLink class="manage-resume" to="/resumes"> <!-- 管理简历入口 -->
        <el-icon><Document /></el-icon> <!-- 管理简历图标 -->
        <span>管理简历</span> <!-- 管理简历文字 -->
      </RouterLink> <!-- 管理简历入口结束 -->
      <div class="ai-status"> <!-- AI 状态区域 -->
        <span class="status-dot" :class="{ offline: !aiReady }"></span> <!-- AI 状态圆点 -->
        <span>AI 状态：{{ aiReady ? '就绪' : '未就绪' }}</span> <!-- AI 状态文字 -->
      </div> <!-- AI 状态区域结束 -->
      <label class="topbar-search"> <!-- 顶部搜索区域 -->
        <el-icon><Search /></el-icon> <!-- 搜索图标 -->
        <input v-model="keyword" type="search" placeholder="搜索职位、公司或技能" @keyup.enter="applyFilters" /> <!-- 搜索输入框 -->
      </label> <!-- 顶部搜索区域结束 -->
      <nav class="topbar-actions"> <!-- 顶部操作区 -->
        <RouterLink class="toolbar-button primary" to="/crawl"> <!-- 抓取岗位入口 -->
          <el-icon><Upload /></el-icon> <!-- 抓取岗位图标 -->
          <span>抓取岗位</span> <!-- 抓取岗位文字 -->
        </RouterLink> <!-- 抓取岗位入口结束 -->
        <button class="toolbar-button" type="button" @click="exportJobs"> <!-- 导出数据按钮 -->
          <el-icon><Download /></el-icon> <!-- 导出数据图标 -->
          <span>导出数据</span> <!-- 导出数据文字 -->
        </button> <!-- 导出数据按钮结束 -->
        <button class="toolbar-button" type="button" :disabled="refreshing" @click="refreshData"> <!-- 刷新数据按钮 -->
          <el-icon :class="{ spinning: refreshing }"><Refresh /></el-icon> <!-- 刷新数据图标 -->
          <span>刷新数据</span> <!-- 刷新数据文字 -->
        </button> <!-- 刷新数据按钮结束 -->
        <button class="icon-button" type="button" title="通知"><el-icon><Bell /></el-icon></button> <!-- 通知按钮 -->
        <button class="icon-button" type="button" title="帮助"><el-icon><QuestionFilled /></el-icon></button> <!-- 帮助按钮 -->
        <span class="avatar" title="当前用户">W</span> <!-- 用户头像 -->
      </nav> <!-- 顶部操作区结束 -->
    </header> <!-- 顶部栏结束 -->
    <div class="layout-body" :class="{ 'sidebar-collapsed': sidebarCollapsed }"> <!-- 主体区域 -->
      <button
        class="sidebar-toggle"
        type="button"
        data-test="sidebar-toggle"
        :aria-label="sidebarCollapsed ? '展开菜单' : '收起菜单'"
        :title="sidebarCollapsed ? '展开菜单' : '收起菜单'"
        @click="toggleSidebar"
      >{{ sidebarCollapsed ? '›' : '‹' }}</button> <!-- 侧栏折叠与展开按钮 -->
      <aside class="sidebar"> <!-- 左侧栏 -->
        <nav class="nav-list"> <!-- 主导航列表 -->
          <RouterLink class="nav-link" active-class="active" to="/"> <!-- 岗位工作台导航 -->
            <el-icon><Briefcase /></el-icon> <!-- 岗位工作台图标 -->
            <span>岗位工作台</span> <!-- 岗位工作台文字 -->
          </RouterLink> <!-- 岗位工作台导航结束 -->
          <RouterLink class="nav-link" active-class="active" to="/resumes"> <!-- 简历库导航 -->
            <el-icon><Document /></el-icon> <!-- 简历库图标 -->
            <span>简历库</span> <!-- 简历库文字 -->
          </RouterLink> <!-- 简历库导航结束 -->
          <RouterLink class="nav-link" active-class="active" to="/crawl"> <!-- 数据抓取导航 -->
            <el-icon><DataBoard /></el-icon> <!-- 数据抓取图标 -->
            <span>数据抓取</span> <!-- 数据抓取文字 -->
          </RouterLink> <!-- 数据抓取导航结束 -->
          <RouterLink class="nav-link" active-class="active" to="/cleaning">
            <el-icon><Tickets /></el-icon>
            <span>清洗中心</span>
          </RouterLink>
          <RouterLink class="nav-link" active-class="active" to="/settings"> <!-- 设置导航 -->
            <el-icon><Setting /></el-icon> <!-- 设置图标 -->
            <span>设置</span> <!-- 设置文字 -->
          </RouterLink> <!-- 设置导航结束 -->
        </nav> <!-- 主导航列表结束 -->
        <template v-if="isJobsPage"> <!-- 岗位工作台专属侧栏开始 -->
          <section class="sidebar-section"> <!-- 我的求职区域 -->
            <h2>我的求职</h2> <!-- 我的求职标题 -->
            <RouterLink v-for="item in jobViews" :key="item.value" class="status-link" :class="{ active: currentView === item.value }" :to="jobViewLink(item.value)"> <!-- 求职状态入口 -->
              <el-icon><component :is="item.icon" /></el-icon> <!-- 求职状态图标 -->
              <span>{{ item.label }}</span> <!-- 求职状态文字 -->
              <strong>{{ viewCount(item.value) }}</strong> <!-- 求职状态数量 -->
            </RouterLink> <!-- 求职状态入口结束 -->
          </section> <!-- 我的求职区域结束 -->
          <section class="sidebar-section filters"> <!-- 筛选条件区域 -->
            <div class="section-heading"> <!-- 筛选标题行 -->
              <h2>筛选条件</h2> <!-- 筛选条件标题 -->
              <button type="button" @click="clearFilters">清空</button> <!-- 清空筛选按钮 -->
            </div> <!-- 筛选标题行结束 -->
            <label>关键词<input v-model="keyword" type="search" placeholder="请输入关键词" @keyup.enter="applyFilters" /></label> <!-- 关键词筛选 -->
            <label>城市<select v-model="city" @change="applyFilters"><option value="">不限</option><option v-for="item in cityOptions" :key="item" :value="item">{{ item }}</option></select></label> <!-- 城市筛选 -->
            <label>工作经验<select v-model="experience" @change="applyFilters"><option value="">不限</option><option v-for="item in experienceOptions" :key="item" :value="item">{{ item }}</option></select></label> <!-- 工作经验筛选 -->
            <label>学历要求<select v-model="education" @change="applyFilters"><option value="">不限</option><option v-for="item in educationOptions" :key="item" :value="item">{{ item }}</option></select></label> <!-- 学历要求筛选 -->
            <label>薪资范围<select v-model="salary" @change="applyFilters"><option value="">不限</option><option value="10">最高薪资 10K+</option><option value="20">最高薪资 20K+</option><option value="30">最高薪资 30K+</option></select></label> <!-- 薪资范围筛选 -->
            <button class="apply-button" type="button" @click="applyFilters">应用筛选</button> <!-- 应用筛选按钮 -->
          </section> <!-- 筛选条件区域结束 -->
        </template> <!-- 岗位工作台专属侧栏结束 -->
      </aside> <!-- 左侧栏结束 -->
      <main class="main-content"> <!-- 右侧主内容区域 -->
        <RouterView /> <!-- 当前路由页面 -->
      </main> <!-- 右侧主内容区域结束 -->
    </div> <!-- 主体区域结束 -->
  </div> <!-- 应用整体布局容器结束 -->
</template> <!-- 模板区域结束 -->

<style scoped> /* 当前组件样式开始 */
.app-layout { min-height: 100vh; color: var(--cp-text); background: var(--cp-bg); } /* 应用整体布局 */
.topbar { position: relative; z-index: 20; height: 72px; display: flex; align-items: center; gap: 12px; padding: 0 22px; background: rgb(255 255 255 / 98%); border-bottom: 1px solid var(--cp-line); box-shadow: 0 1px 10px rgb(15 23 42 / 4%); } /* 顶部栏布局 */
.brand { flex: 0 0 200px; display: flex; align-items: center; gap: 12px; color: var(--cp-teal-dark); font-size: 23px; font-weight: 800; } /* 品牌样式 */
.brand-mark { width: 34px; height: 34px; display: grid; place-items: center; border-radius: var(--cp-radius); color: #fff; background: var(--cp-teal); font-weight: 900; } /* 品牌标记样式 */
.resume-chip { width: 265px; height: 48px; display: flex; align-items: center; gap: 10px; padding: 0 14px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel); } /* 当前简历入口样式 */
.resume-chip > .el-icon { color: var(--cp-teal); font-size: 20px; } /* 当前简历图标样式 */
.resume-copy { min-width: 0; display: grid; gap: 2px; } /* 当前简历文字布局 */
.resume-copy small { color: var(--cp-muted); } /* 当前简历标签样式 */
.resume-copy strong { overflow: hidden; color: var(--cp-text); text-overflow: ellipsis; white-space: nowrap; } /* 当前简历名称样式 */
.manage-resume, .toolbar-button { height: 42px; display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding: 0 13px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); color: var(--cp-text); background: var(--cp-panel); cursor: pointer; white-space: nowrap; } /* 工具按钮基础样式 */
.manage-resume:hover, .toolbar-button:hover { border-color: var(--cp-teal); color: var(--cp-teal-dark); } /* 工具按钮悬停样式 */
.ai-status { display: flex; align-items: center; gap: 8px; color: var(--cp-text); white-space: nowrap; } /* AI 状态样式 */
.status-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--cp-green); box-shadow: 0 0 0 4px rgb(21 147 95 / 12%); } /* AI 在线圆点 */
.status-dot.offline { background: var(--cp-red); box-shadow: 0 0 0 4px rgb(220 76 76 / 12%); } /* AI 离线圆点 */
.topbar-search { min-width: 180px; max-width: 430px; height: 42px; display: flex; flex: 1 1 320px; align-items: center; gap: 9px; margin-left: auto; padding: 0 13px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); color: var(--cp-faint); background: var(--cp-panel); } /* 顶部搜索样式 */
.topbar-search input { min-width: 0; width: 100%; border: 0; outline: 0; color: var(--cp-text); background: transparent; } /* 顶部搜索输入框 */
.topbar-actions { display: flex; align-items: center; gap: 8px; } /* 顶部操作区布局 */
.toolbar-button.primary { border-color: var(--cp-teal); color: var(--cp-teal-dark); } /* 主工具按钮样式 */
.toolbar-button:disabled { opacity: 0.6; cursor: wait; } /* 禁用工具按钮样式 */
.icon-button { width: 36px; height: 36px; display: grid; place-items: center; border: 0; color: var(--cp-muted); background: transparent; cursor: pointer; font-size: 18px; } /* 图标按钮样式 */
.icon-button:hover { color: var(--cp-teal-dark); } /* 图标按钮悬停样式 */
.avatar { width: 36px; height: 36px; display: grid; place-items: center; border-radius: 50%; color: #fff; background: #123a43; font-weight: 700; } /* 用户头像样式 */
.spinning { animation: spin 0.9s linear infinite; } /* 刷新旋转状态 */
.layout-body { height: calc(100vh - 72px); position: relative; display: grid; grid-template-columns: 232px minmax(0, 1fr); transition: grid-template-columns 180ms ease; } /* 主体布局 */
.layout-body.sidebar-collapsed { grid-template-columns: 0 minmax(0, 1fr); } /* 侧栏完全折叠后的主体布局 */
.sidebar { min-height: 0; overflow-y: auto; border-right: 1px solid var(--cp-line); background: var(--cp-panel); } /* 左侧栏样式 */
.sidebar-collapsed .sidebar { visibility: hidden; overflow: hidden; border-right: 0; } /* 折叠时彻底隐藏侧栏内容 */
.sidebar-toggle { width: 30px; height: 38px; position: absolute; top: 14px; left: 216px; z-index: 12; display: grid; place-items: center; padding: 0; border: 1px solid var(--cp-line); border-radius: 9px; color: var(--cp-muted); background: var(--cp-panel); box-shadow: 0 6px 18px rgb(15 23 42 / 10%); cursor: pointer; font-size: 24px; line-height: 1; transition: left 180ms ease, border-color 160ms ease, color 160ms ease; } /* 侧栏边缘折叠按钮 */
.sidebar-toggle:hover { border-color: var(--cp-teal); color: var(--cp-teal-dark); } /* 侧栏按钮悬停样式 */
.sidebar-collapsed .sidebar-toggle { left: 12px; } /* 折叠后保留左边缘展开按钮 */
.nav-list { display: grid; gap: 4px; padding: 14px 12px; } /* 主导航列表样式 */
.nav-link { min-height: 42px; display: flex; align-items: center; gap: 10px; padding: 0 14px; border-radius: var(--cp-radius); color: var(--cp-muted); } /* 主导航项样式 */
.nav-link:hover { background: #f1f5f9; } /* 主导航悬停样式 */
.nav-link.active { color: var(--cp-teal-dark); background: var(--cp-teal-soft); font-weight: 800; } /* 主导航激活样式 */
.sidebar-section { padding: 16px 14px; border-top: 1px solid var(--cp-line); } /* 左侧栏分区样式 */
.sidebar-section h2 { margin: 0 0 10px; font-size: 14px; color: var(--cp-text); } /* 左侧栏分区标题 */
.status-link { min-height: 38px; display: grid; grid-template-columns: 20px 1fr auto; align-items: center; gap: 8px; padding: 0 8px; border-radius: 6px; color: var(--cp-muted); } /* 求职状态入口样式 */
.status-link:hover { background: #f7fafc; } /* 求职状态入口悬停样式 */
.status-link.active { color: var(--cp-teal-dark); background: var(--cp-teal-soft); font-weight: 700; } /* 求职状态入口激活样式 */
.status-link strong { color: inherit; font-size: 13px; font-weight: 600; } /* 求职状态数量样式 */
.section-heading { display: flex; align-items: center; justify-content: space-between; } /* 筛选标题行布局 */
.section-heading button { border: 0; color: var(--cp-muted); background: transparent; cursor: pointer; } /* 清空筛选按钮样式 */
.filters { display: grid; gap: 12px; } /* 筛选区布局 */
.filters label { display: grid; gap: 6px; color: var(--cp-text); font-size: 13px; font-weight: 600; } /* 筛选字段标签 */
.filters input, .filters select { width: 100%; height: 34px; padding: 0 10px; border: 1px solid var(--cp-line); border-radius: 6px; outline: 0; color: var(--cp-text); background: var(--cp-panel); font-weight: 400; } /* 筛选输入控件 */
.filters input:focus, .filters select:focus { border-color: var(--cp-teal); } /* 筛选控件聚焦样式 */
.apply-button { height: 36px; border: 1px solid var(--cp-teal); border-radius: 6px; color: #fff; background: var(--cp-teal); cursor: pointer; } /* 应用筛选按钮样式 */
.main-content { min-width: 0; min-height: 0; overflow: auto; background: var(--cp-bg); } /* 主内容区样式 */
@keyframes spin { to { transform: rotate(360deg); } } /* 刷新图标动画 */
@media (max-width: 1580px) { .brand { flex-basis: 170px; } .resume-chip { width: 220px; } .manage-resume span, .toolbar-button span { display: none; } .manage-resume, .toolbar-button { width: 42px; padding: 0; } .topbar-search { max-width: 320px; } } /* 中等宽度顶栏适配 */
@media (max-width: 1200px) { .topbar { height: auto; min-height: 72px; flex-wrap: wrap; align-content: center; padding: 10px 16px; } .brand { flex: 0 0 auto; } .resume-chip { width: min(260px, calc(100vw - 32px)); } .ai-status { margin-left: auto; } .topbar-search { order: 2; flex: 1 0 100%; max-width: none; margin-left: 0; } .topbar-actions { margin-left: auto; } .layout-body { height: auto; min-height: calc(100vh - 92px); grid-template-columns: 220px minmax(0, 1fr); } .layout-body.sidebar-collapsed { grid-template-columns: 0 minmax(0, 1fr); } .sidebar-toggle { left: 204px; } .sidebar-collapsed .sidebar-toggle { left: 12px; } } /* 窄桌面顶栏换行适配 */
@media (max-width: 900px) { .topbar { gap: 8px; } .brand { flex-basis: 150px; font-size: 20px; } .brand-mark { width: 32px; height: 32px; } .resume-chip { width: 210px; } .layout-body { grid-template-columns: 72px minmax(0, 1fr); } .layout-body.sidebar-collapsed { grid-template-columns: 0 minmax(0, 1fr); } .sidebar-toggle { left: 56px; } .sidebar-collapsed .sidebar-toggle { left: 12px; } .sidebar { overflow: visible; } .nav-list { padding: 10px; } .nav-link { justify-content: center; padding: 0; } .nav-link span { display: none; } .sidebar-section { display: none; } } /* 平板宽度侧栏收起为图标栏 */
@media (max-width: 680px) { .topbar { padding: 8px 10px; } .brand { flex-basis: auto; } .brand span:last-child { display: none; } .resume-chip { flex: 1 1 180px; width: auto; min-width: 0; } .manage-resume, .toolbar-button, .icon-button { width: 36px; height: 36px; } .ai-status { order: 1; width: 100%; margin-left: 0; } .topbar-actions { order: 3; width: 100%; justify-content: flex-end; } .topbar-search { height: 38px; } .avatar { width: 32px; height: 32px; } .layout-body { min-height: calc(100vh - 154px); grid-template-columns: 56px minmax(0, 1fr); } .layout-body.sidebar-collapsed { grid-template-columns: 0 minmax(0, 1fr); } .sidebar-toggle { left: 40px; } .sidebar-collapsed .sidebar-toggle { left: 8px; } .nav-list { padding: 8px 6px; } .nav-link { min-height: 38px; } } /* 手机宽度顶栏和图标栏适配 */
</style> <!-- 当前组件样式结束 -->
