<script setup lang="ts"> // 使用 Vue setup 语法并启用 TypeScript
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue' // 导入响应式、计算属性和生命周期能力
import { useRoute, useRouter } from 'vue-router' // 导入当前路由和路由跳转能力
import { ElMessage } from 'element-plus' // 导入消息提示组件
import { Clock, DocumentAdd, MagicStick, Star, StarFilled } from '@element-plus/icons-vue' // 导入页面操作图标
import { bossAssistApply, generateJobGreeting, getJob, listJobs, updateApplicationStatus, updateReviewStatus } from '@/api/jobs' // 导入岗位读取、投递辅助和状态接口
import { getAiConfig, listResumeMatches, matchResumeWithJob } from '@/api/ai' // 导入 AI 配置、匹配历史和匹配接口
import { customizeResumeFromJob, getActiveResume } from '@/api/resumes' // 导入当前启用简历和定制简历接口
import type { AiConfig, Job, JobApplyAssist, Resume, ResumeMatch } from '@/api/types' // 导入页面数据类型

type SortMode = 'newest' | 'salary' | 'ai' // 定义岗位排序方式

const route = useRoute() // 获取当前路由
const router = useRouter() // 获取路由跳转能力
const jobs = ref<Job[]>([]) // 保存完整岗位列表
const selectedJob = ref<Job | null>(null) // 保存当前岗位详情
const selectedJobId = ref<number | null>(null) // 保存当前岗位 ID
const activeResume = ref<Resume | null>(null) // 保存当前启用简历
const latestMatch = ref<ResumeMatch | null>(null) // 保存最新简历匹配结果
const matchHistory = ref<ResumeMatch[]>([]) // 保存当前岗位全部匹配历史
const latestApplyAssist = ref<JobApplyAssist | null>(null) // 保存最新 BOSS 半自动投递辅助记录
const aiConfig = ref<AiConfig | null>(null) // 保存 AI 配置状态
const sortMode = ref<SortMode>('newest') // 保存岗位排序方式
const loadingJobs = ref(false) // 控制岗位列表加载状态
const loadingDetail = ref(false) // 控制岗位详情加载状态
const matching = ref(false) // 控制 AI 匹配加载状态
const customizing = ref(false) // 控制创建岗位定制简历加载状态
const generatingGreeting = ref(false) // 控制打招呼语生成加载状态
const assistingApply = ref(false) // 控制 BOSS 半自动投递辅助加载状态
const markingApplied = ref(false) // 控制标记已投递加载状态
const favoriteLoading = ref(false) // 控制收藏按钮加载状态
const historyVisible = ref(false) // 控制匹配历史弹窗
const errorMessage = ref('') // 保存页面错误信息

const filteredJobs = computed(() => { // 计算经过状态、筛选和排序后的岗位
  const view = String(route.query.view || 'passed') // 读取当前岗位视图
  const query = String(route.query.q || '').trim().toLowerCase() // 读取关键词并转小写
  const city = String(route.query.city || '') // 读取城市筛选
  const experience = String(route.query.exp || '') // 读取经验筛选
  const education = String(route.query.edu || '') // 读取学历筛选
  const salary = Number(route.query.salary || 0) // 读取最低期望最高薪资
  let result = [...jobs.value] // 复制完整岗位列表
  if (view === 'passed') result = result.filter((job) => job.filter_status === 'passed') // 筛选规则通过岗位
  if (view === 'liked') result = result.filter((job) => job.review_status === 'liked') // 筛选喜欢岗位
  if (view === 'applied') result = result.filter((job) => Boolean(job.application_status && job.application_status !== 'not_applied')) // 筛选已投递岗位
  if (view === 'rejected') result = result.filter((job) => job.application_status === 'rejected') // 筛选被拒岗位
  if (view === 'ai') result = result.filter((job) => job.latest_ai_score !== null && job.latest_ai_score !== undefined) // 筛选已有 AI 评估岗位
  if (query) result = result.filter((job) => matchesKeyword(job, query)) // 应用关键词筛选
  if (city) result = result.filter((job) => job.city === city) // 应用城市筛选
  if (experience) result = result.filter((job) => job.experience === experience) // 应用经验筛选
  if (education) result = result.filter((job) => job.education === education) // 应用学历筛选
  if (salary) result = result.filter((job) => salaryUpperBound(job.salary) >= salary) // 应用薪资筛选
  if (sortMode.value === 'salary') result.sort((left, right) => salaryUpperBound(right.salary) - salaryUpperBound(left.salary)) // 按最高薪资倒序排列
  if (sortMode.value === 'ai') result.sort((left, right) => (right.latest_ai_score ?? -1) - (left.latest_ai_score ?? -1)) // 按 AI 分数倒序排列
  if (sortMode.value === 'newest') result.sort((left, right) => right.id - left.id) // 按岗位 ID 倒序排列
  return result // 返回最终岗位列表
}) // 岗位筛选计算结束

const currentScore = computed(() => latestMatch.value?.score ?? 0) // 计算当前匹配分数
const currentGrade = computed(() => latestMatch.value?.grade || '-') // 计算当前匹配等级
const isFavorite = computed(() => selectedJob.value?.review_status === 'liked') // 判断当前岗位是否收藏
const reportUpdatedText = computed(() => latestMatch.value ? `更新于 ${formatRelativeTime(latestMatch.value.created_at)}` : '暂无报告') // 计算报告更新时间文字
const scoreStatus = computed<'success' | 'warning' | 'exception'>(() => { // 计算分数颜色状态
  if (currentScore.value >= 75) return 'success' // 75 分以上显示成功色
  if (currentScore.value >= 60) return 'warning' // 60 到 74 分显示警告色
  return 'exception' // 60 分以下显示风险色
}) // 分数颜色状态计算结束

onMounted(() => { // 页面挂载后执行
  window.addEventListener('careerpilot:refresh-jobs', handleExternalRefresh) // 监听顶栏刷新事件
  void loadInitialData() // 启动页面初始加载
}) // 页面挂载逻辑结束

onBeforeUnmount(() => { // 页面卸载前执行
  window.removeEventListener('careerpilot:refresh-jobs', handleExternalRefresh) // 移除顶栏刷新监听
}) // 页面卸载逻辑结束

watch(() => route.fullPath, () => { // 监听筛选路由变化
  void syncSelectedJob() // 确保选中岗位仍在筛选结果中
}) // 筛选路由监听结束

async function loadInitialData() { // 定义初始数据加载函数
  await Promise.all([loadAiConfig(), loadActiveResume()]) // 并行读取 AI 配置和当前简历
  await loadJobs() // 读取完整岗位列表
} // 初始数据加载函数结束

async function loadAiConfig() { // 定义读取 AI 配置函数
  try { // 开始捕获配置接口异常
    aiConfig.value = await getAiConfig() // 调用 AI 配置接口
  } catch { // 配置读取失败时进入这里
    aiConfig.value = null // 失败时置空但不阻塞页面
  } // 配置接口异常处理结束
} // 读取 AI 配置函数结束

async function loadActiveResume() { // 定义读取当前简历函数
  try { // 开始捕获简历接口异常
    activeResume.value = await getActiveResume() // 调用当前启用简历接口
  } catch { // 简历读取失败时进入这里
    activeResume.value = null // 失败时置空并在匹配前提示
  } // 简历接口异常处理结束
} // 读取当前简历函数结束

async function loadJobs() { // 定义读取岗位列表函数
  loadingJobs.value = true // 开启岗位列表加载状态
  errorMessage.value = '' // 清空旧错误
  try { // 开始捕获岗位接口异常
    const response = await listJobs({ limit: 500 }) // 读取最多 500 条岗位用于客户端筛选
    jobs.value = response.items // 保存完整岗位列表
    await syncSelectedJob() // 同步当前选中岗位
  } catch (error) { // 岗位读取失败时进入这里
    errorMessage.value = error instanceof Error ? error.message : '岗位列表加载失败' // 保存可读错误
  } finally { // 无论成功失败都执行
    loadingJobs.value = false // 关闭岗位列表加载状态
  } // 岗位接口异常处理结束
} // 读取岗位列表函数结束

async function syncSelectedJob() { // 定义同步当前岗位函数
  const routeJobId = Number(route.query.jobId || 0) // 读取从编辑页返回时携带的目标岗位 ID
  const routed = routeJobId ? filteredJobs.value.find((job) => job.id === routeJobId) : undefined // 根据路由岗位 ID 查找目标岗位
  const current = filteredJobs.value.find((job) => job.id === selectedJobId.value) // 查找筛选结果中的当前岗位
  const target = routed ?? current ?? filteredJobs.value[0] // 优先使用路由指定岗位，其次使用当前岗位，最后选择第一条
  if (!target) { // 判断筛选结果是否为空
    clearSelectedJob() // 清空岗位详情
    return // 结束同步流程
  } // 空结果判断结束
  if (target.id !== selectedJobId.value || !selectedJob.value) await selectJob(target) // 岗位变化时读取新详情
} // 同步当前岗位函数结束

async function selectJob(job: Job) { // 定义选择岗位函数
  selectedJobId.value = job.id // 保存当前岗位 ID
  loadingDetail.value = true // 开启岗位详情加载状态
  latestMatch.value = null // 清空旧匹配报告
  matchHistory.value = [] // 清空旧匹配历史
  latestApplyAssist.value = null // 清空旧投递辅助记录
  try { // 开始捕获详情接口异常
    selectedJob.value = await getJob(job.id) // 读取岗位详情
    await loadMatchHistory(job.id) // 读取岗位匹配历史
  } catch (error) { // 详情读取失败时进入这里
    errorMessage.value = error instanceof Error ? error.message : '岗位详情加载失败' // 保存可读错误
  } finally { // 无论成功失败都执行
    loadingDetail.value = false // 关闭岗位详情加载状态
  } // 详情接口异常处理结束
} // 选择岗位函数结束

async function loadMatchHistory(jobId: number) { // 定义读取匹配历史函数
  try { // 开始捕获匹配历史异常
    const response = await listResumeMatches(jobId) // 调用匹配历史接口
    matchHistory.value = response.items // 保存全部匹配记录
    latestMatch.value = response.items[0] ?? null // 使用最新一条作为当前报告
  } catch { // 匹配历史读取失败时进入这里
    matchHistory.value = [] // 清空匹配历史
    latestMatch.value = null // 清空当前匹配报告
  } // 匹配历史异常处理结束
} // 读取匹配历史函数结束

async function handleMatch() { // 定义触发简历匹配函数
  if (!selectedJob.value) return // 没有选中岗位时直接结束
  if (!activeResume.value) { // 判断是否存在启用简历
    ElMessage.warning('请先在简历库启用一份简历') // 提示用户启用简历
    return // 阻止继续调用 AI
  } // 启用简历检查结束
  if (!aiConfig.value?.ready) { // 判断 AI 配置是否就绪
    ElMessage.warning('AI 配置尚未就绪') // 提示检查 AI 配置
    return // 阻止继续调用 AI
  } // AI 配置检查结束
  matching.value = true // 开启匹配加载状态
  try { // 开始捕获匹配接口异常
    const result = await matchResumeWithJob(selectedJob.value.id) // 调用简历岗位匹配接口
    latestMatch.value = result // 保存最新匹配结果
    matchHistory.value = [result, ...matchHistory.value] // 把新结果加入匹配历史首位
    ElMessage.success('简历匹配完成') // 提示匹配成功
  } catch (error) { // 匹配失败时进入这里
    ElMessage.error(error instanceof Error ? error.message : '简历匹配失败') // 提示匹配失败原因
  } finally { // 无论成功失败都执行
    matching.value = false // 关闭匹配加载状态
  } // 匹配接口异常处理结束
} // 触发简历匹配函数结束

async function handleCustomizeResume() { // 定义创建岗位定制简历函数
  if (!selectedJob.value) return // 没有选中岗位时直接结束
  if (!activeResume.value) { // 判断是否存在启用简历
    ElMessage.warning('请先在简历库启用一份基础简历') // 提示用户启用基础简历
    return // 阻止继续创建
  } // 启用简历检查结束
  customizing.value = true // 开启创建加载状态
  try { // 开始调用创建接口
    const customResume = await customizeResumeFromJob(selectedJob.value.id) // 请求后端从当前岗位复制定制简历
    ElMessage.success('已创建岗位定制简历') // 提示创建成功
    void router.push({ name: 'resume-editor', params: { resumeId: String(customResume.id) } }) // 跳转到简历定制编辑页
  } catch (error) { // 捕获创建异常
    ElMessage.error(error instanceof Error ? error.message : '定制简历创建失败') // 提示创建失败原因
  } finally { // 无论成功失败都执行
    customizing.value = false // 关闭创建加载状态
  } // 创建接口流程结束
} // 创建岗位定制简历函数结束

async function toggleFavorite() { // 定义切换收藏状态函数
  if (!selectedJob.value) return // 没有选中岗位时直接结束
  favoriteLoading.value = true // 开启收藏加载状态
  try { // 开始捕获收藏接口异常
    const status = isFavorite.value ? 'pending' : 'liked' // 根据当前状态决定下一状态
    const updated = await updateReviewStatus(selectedJob.value.id, { status }) // 调用人工筛选状态接口
    selectedJob.value = { ...selectedJob.value, ...updated } // 合并更新后的岗位详情
    const index = jobs.value.findIndex((job) => job.id === updated.id) // 查找完整岗位列表中的对应岗位
    if (index >= 0) jobs.value[index] = { ...jobs.value[index], ...updated } // 同步完整岗位列表中的收藏状态
    ElMessage.success(status === 'liked' ? '已收藏岗位' : '已取消收藏') // 提示收藏状态变化
  } catch (error) { // 收藏失败时进入这里
    ElMessage.error(error instanceof Error ? error.message : '收藏状态更新失败') // 提示收藏失败原因
  } finally { // 无论成功失败都执行
    favoriteLoading.value = false // 关闭收藏加载状态
  } // 收藏接口异常处理结束
} // 切换收藏状态函数结束

async function handleGenerateGreeting() { // 定义生成 BOSS 打招呼语函数
  if (!selectedJob.value) return // 没有选中岗位时直接结束
  if (!aiConfig.value?.ready) { // 判断 AI 配置是否就绪
    ElMessage.warning('AI 配置尚未就绪') // 提示用户检查 AI 配置
    return // 阻止继续生成
  } // AI 配置检查结束
  generatingGreeting.value = true // 开启生成加载状态
  try { // 开始捕获生成接口异常
    latestApplyAssist.value = await generateJobGreeting(selectedJob.value.id) // 调用后端生成打招呼语并写入记录
    ElMessage.success('打招呼语已生成') // 提示生成成功
  } catch (error) { // 生成失败时进入这里
    ElMessage.error(error instanceof Error ? error.message : '打招呼语生成失败') // 展示可读错误
  } finally { // 无论成功失败都执行
    generatingGreeting.value = false // 关闭生成加载状态
  } // 生成接口异常处理结束
} // 生成 BOSS 打招呼语函数结束

async function handleBossAssistApply() { // 定义启动 BOSS 半自动投递辅助函数
  if (!selectedJob.value || !latestApplyAssist.value) return // 没有岗位或辅助记录时直接结束
  assistingApply.value = true // 开启辅助投递加载状态
  try { // 开始捕获辅助投递接口异常
    const result = await bossAssistApply(selectedJob.value.id, { assist_id: latestApplyAssist.value.id }) // 调用后端半自动投递辅助
    latestApplyAssist.value = { // 合并最新辅助状态
      ...latestApplyAssist.value,
      assist_status: result.assist_status,
      error_message: result.assist_status === 'filled' ? null : result.message,
    } // 辅助记录更新结束
    ElMessage.info(result.message) // 展示后端返回的人机协作提示
  } catch (error) { // 辅助投递失败时进入这里
    ElMessage.error(error instanceof Error ? error.message : '半自动投递启动失败') // 展示可读错误
  } finally { // 无论成功失败都执行
    assistingApply.value = false // 关闭辅助投递加载状态
  } // 辅助投递接口异常处理结束
} // 启动 BOSS 半自动投递辅助函数结束

async function handleMarkApplied() { // 定义标记岗位已投递函数
  if (!selectedJob.value) return // 没有选中岗位时直接结束
  markingApplied.value = true // 开启标记已投递加载状态
  try { // 开始捕获标记接口异常
    const updated = await updateApplicationStatus(selectedJob.value.id, { // 调用现有投递状态接口
      status: 'applied',
      notes: latestApplyAssist.value?.greeting_text || null,
    })
    selectedJob.value = { ...selectedJob.value, ...updated } // 同步岗位详情
    const index = jobs.value.findIndex((job) => job.id === updated.id) // 查找列表中的同一岗位
    if (index >= 0) jobs.value[index] = { ...jobs.value[index], ...updated } // 同步岗位列表
    ElMessage.success('已标记为已投递') // 提示标记成功
  } catch (error) { // 标记失败时进入这里
    ElMessage.error(error instanceof Error ? error.message : '标记投递失败') // 展示可读错误
  } finally { // 无论成功失败都执行
    markingApplied.value = false // 关闭标记加载状态
  } // 标记接口异常处理结束
} // 标记岗位已投递函数结束

async function copyGreeting() { // 定义复制打招呼语函数
  if (!latestApplyAssist.value?.greeting_text) return // 没有可复制文本时直接结束
  await navigator.clipboard.writeText(latestApplyAssist.value.greeting_text) // 写入系统剪贴板
  ElMessage.success('打招呼语已复制') // 提示复制成功
} // 复制打招呼语函数结束

function openMatchHistory() { // 定义打开匹配历史函数
  if (matchHistory.value.length === 0) { // 判断是否存在匹配历史
    ElMessage.info('当前岗位还没有匹配历史') // 提示没有匹配历史
    return // 结束打开流程
  } // 匹配历史空状态判断结束
  historyVisible.value = true // 打开匹配历史弹窗
} // 打开匹配历史函数结束

function handleExternalRefresh() { // 定义顶栏刷新事件处理函数
  void loadJobs() // 重新请求岗位列表
} // 顶栏刷新事件处理函数结束

function clearSelectedJob() { // 定义清空当前岗位函数
  selectedJob.value = null // 清空岗位详情
  selectedJobId.value = null // 清空岗位 ID
  latestMatch.value = null // 清空匹配报告
  matchHistory.value = [] // 清空匹配历史
  latestApplyAssist.value = null // 清空投递辅助记录
} // 清空当前岗位函数结束

function matchesKeyword(job: Job, query: string) { // 定义关键词匹配函数
  const content = [job.title, job.company, job.industry, job.description].filter(Boolean).join(' ').toLowerCase() // 组合可搜索岗位文本
  return content.includes(query) // 返回是否包含关键词
} // 关键词匹配函数结束

function salaryUpperBound(value?: string | null) { // 定义提取最高薪资函数
  if (!value) return 0 // 没有薪资时返回零
  const range = value.match(/(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*[Kk]/) // 匹配 K 制薪资区间
  if (range?.[2]) return Number(range[2]) // 返回区间上限
  const single = value.match(/(\d+(?:\.\d+)?)\s*[Kk]/) // 匹配单个 K 制薪资
  return single?.[1] ? Number(single[1]) : 0 // 返回单个薪资或零
} // 提取最高薪资函数结束

function jobMeta(job: Job) { // 定义岗位元信息函数
  return [job.city, job.experience, job.education, job.company_size].filter((item): item is string => Boolean(item)) // 过滤空字段并返回元信息
} // 岗位元信息函数结束

function jobTags(job: Job) { // 定义岗位补充标签函数
  return [job.industry, job.source, job.filter_status].filter((item): item is string => Boolean(item)).slice(0, 4) // 过滤空字段并限制标签数量
} // 岗位补充标签函数结束

function isSelectedJob(job: Job) { // 定义判断当前岗位函数
  return selectedJobId.value === job.id // ID 相同则认为被选中
} // 判断当前岗位函数结束

function text(value?: string | null, fallback = '-') { // 定义安全文本函数
  return value && value.trim().length > 0 ? value : fallback // 有内容时返回原文，否则返回兜底文字
} // 安全文本函数结束

function formatDate(value?: string | null) { // 定义日期格式化函数
  return value ? value.replace('T', ' ').slice(0, 19) : '-' // 有日期时显示到秒，没有日期时显示短横线
} // 日期格式化函数结束

function formatRelativeTime(value?: string | null) { // 定义相对时间格式化函数
  if (!value) return '刚刚' // 没有时间时显示刚刚
  const date = new Date(value.replace(' ', 'T')) // 把 SQLite 时间转换为日期对象
  if (Number.isNaN(date.getTime())) return formatDate(value) // 无法解析时返回原始格式化时间
  const minutes = Math.max(0, Math.floor((Date.now() - date.getTime()) / 60000)) // 计算距现在的分钟数
  if (minutes < 1) return '刚刚' // 一分钟内显示刚刚
  if (minutes < 60) return `${minutes} 分钟前` // 一小时内显示分钟
  const hours = Math.floor(minutes / 60) // 计算小时数
  if (hours < 24) return `${hours} 小时前` // 一天内显示小时
  return formatDate(value).slice(0, 10) // 更早时间显示日期
} // 相对时间格式化函数结束
</script> <!-- 脚本区域结束 -->

<template> <!-- 页面模板开始 -->
  <section class="jobs-page"> <!-- 岗位工作台根容器 -->
    <el-alert v-if="errorMessage" class="page-alert" type="error" :title="errorMessage" show-icon /> <!-- 页面错误提示 -->
    <main class="workbench-grid"> <!-- 三栏工作台布局 -->
      <aside class="workbench-column job-list-panel"> <!-- 岗位列表栏 -->
        <header class="column-header"> <!-- 岗位列表栏头部 -->
          <h1>共 {{ filteredJobs.length }} 个职位</h1> <!-- 岗位筛选结果数量 -->
          <select v-model="sortMode" aria-label="岗位排序"> <!-- 岗位排序控件 -->
            <option value="newest">默认排序</option> <!-- 默认排序选项 -->
            <option value="salary">薪资最高</option> <!-- 薪资排序选项 -->
            <option value="ai">AI 评分</option> <!-- AI 评分排序选项 -->
          </select> <!-- 岗位排序控件结束 -->
        </header> <!-- 岗位列表栏头部结束 -->
        <el-skeleton v-if="loadingJobs" :rows="8" animated /> <!-- 岗位列表加载状态 -->
        <el-empty v-else-if="filteredJobs.length === 0" description="没有符合条件的岗位" /> <!-- 岗位列表空状态 -->
        <el-scrollbar v-else class="job-scroll"> <!-- 岗位列表滚动容器 -->
          <button v-for="job in filteredJobs" :key="job.id" class="job-card" :class="{ active: isSelectedJob(job) }" type="button" @click="selectJob(job)"> <!-- 单个岗位卡片 -->
            <div class="job-card-title"> <!-- 岗位卡片标题行 -->
              <strong>{{ text(job.title, '未命名岗位') }}</strong> <!-- 岗位名称 -->
              <em>{{ text(job.salary, '薪资未知') }}</em> <!-- 岗位薪资 -->
            </div> <!-- 岗位卡片标题行结束 -->
            <span class="company-name">{{ text(job.company, '未知公司') }}</span> <!-- 公司名称 -->
            <small>{{ jobMeta(job).join(' · ') || '暂无岗位信息' }}</small> <!-- 岗位元信息 -->
            <div class="job-card-tags"> <!-- 岗位卡片标签行 -->
              <span v-for="item in jobTags(job)" :key="item">{{ item }}</span> <!-- 岗位标签 -->
              <span v-if="job.latest_ai_score !== null && job.latest_ai_score !== undefined" class="match-tag">AI {{ job.latest_ai_score }}</span> <!-- AI 评分标签 -->
            </div> <!-- 岗位卡片标签行结束 -->
          </button> <!-- 单个岗位卡片结束 -->
        </el-scrollbar> <!-- 岗位列表滚动容器结束 -->
      </aside> <!-- 岗位列表栏结束 -->
      <section class="workbench-column job-detail-panel"> <!-- 岗位详情栏 -->
        <header class="column-header"> <!-- 岗位详情栏头部 -->
          <h1>岗位详情</h1> <!-- 岗位详情标题 -->
          <el-button v-if="selectedJob" :icon="isFavorite ? StarFilled : Star" :loading="favoriteLoading" @click="toggleFavorite">{{ isFavorite ? '已收藏' : '收藏' }}</el-button> <!-- 收藏岗位按钮 -->
        </header> <!-- 岗位详情栏头部结束 -->
        <el-skeleton v-if="loadingDetail" :rows="10" animated /> <!-- 岗位详情加载状态 -->
        <el-empty v-else-if="!selectedJob" description="请选择一个岗位" /> <!-- 岗位详情空状态 -->
        <article v-else class="detail-card"> <!-- 岗位详情内容 -->
          <div class="detail-title-row"> <!-- 岗位标题区域 -->
            <div> <!-- 岗位标题文字容器 -->
              <h2>{{ text(selectedJob.title, '未命名岗位') }}</h2> <!-- 岗位标题 -->
              <p>{{ text(selectedJob.company, '未知公司') }}</p> <!-- 公司名称 -->
            </div> <!-- 岗位标题文字容器结束 -->
            <strong>{{ text(selectedJob.salary, '薪资未知') }}</strong> <!-- 岗位薪资 -->
          </div> <!-- 岗位标题区域结束 -->
          <div class="meta-row"> <!-- 岗位元信息标签行 -->
            <el-tag v-for="item in jobMeta(selectedJob)" :key="item" effect="plain">{{ item }}</el-tag> <!-- 岗位元信息标签 -->
          </div> <!-- 岗位元信息标签行结束 -->
          <div class="meta-row secondary"> <!-- 岗位补充标签行 -->
            <el-tag v-for="item in jobTags(selectedJob)" :key="item" type="info" effect="plain">{{ item }}</el-tag> <!-- 岗位补充标签 -->
          </div> <!-- 岗位补充标签行结束 -->
          <div class="detail-divider"></div> <!-- 岗位头部与正文分割线 -->
          <h3>职位描述</h3> <!-- 职位描述标题 -->
          <p class="description">{{ text(selectedJob.description, '暂无职位描述') }}</p> <!-- 职位描述正文 -->
          <div class="detail-divider"></div> <!-- 职位描述与来源分割线 -->
          <dl class="source-list"> <!-- 岗位来源信息 -->
            <div><dt>职位来源</dt><dd>{{ text(selectedJob.source, '未知来源') }}</dd></div> <!-- 岗位来源行 -->
            <div><dt>职位链接</dt><dd><a v-if="selectedJob.job_url" :href="selectedJob.job_url" target="_blank" rel="noreferrer">{{ selectedJob.job_url }}</a><span v-else>-</span></dd></div> <!-- 岗位链接行 -->
          </dl> <!-- 岗位来源信息结束 -->
          <footer class="detail-footer">发布时间：{{ formatDate(selectedJob.created_at) }} <span>更新时间：{{ formatDate(selectedJob.updated_at) }}</span></footer> <!-- 岗位时间信息 -->
        </article> <!-- 岗位详情内容结束 -->
      </section> <!-- 岗位详情栏结束 -->
      <aside class="workbench-column match-panel"> <!-- 简历匹配报告栏 -->
        <header class="column-header"> <!-- 简历匹配栏头部 -->
          <h1>简历匹配报告</h1> <!-- 简历匹配标题 -->
          <span>{{ reportUpdatedText }}</span> <!-- 报告更新时间 -->
        </header> <!-- 简历匹配栏头部结束 -->
        <section class="apply-assist-card"> <!-- BOSS 半自动投递辅助面板 -->
          <h2>BOSS 半自动投递</h2> <!-- 投递辅助标题 -->
          <div class="apply-actions"> <!-- 投递辅助主操作区 -->
            <el-button data-test="generate-greeting" :loading="generatingGreeting" @click="handleGenerateGreeting">生成打招呼语</el-button> <!-- 生成打招呼语按钮 -->
            <el-button data-test="boss-assist-apply" type="primary" :disabled="!latestApplyAssist" :loading="assistingApply" @click="handleBossAssistApply">半自动投递到 BOSS</el-button> <!-- 半自动投递辅助按钮 -->
          </div> <!-- 投递辅助主操作区结束 -->
          <p v-if="!latestApplyAssist" class="muted-text">先生成打招呼语，再打开 BOSS 辅助投递。</p> <!-- 未生成时的提示 -->
          <div v-else class="greeting-box"> <!-- 打招呼语展示区 -->
            <small>状态：{{ latestApplyAssist.assist_status }}</small> <!-- 辅助状态 -->
            <p>{{ latestApplyAssist.greeting_text }}</p> <!-- 打招呼语正文 -->
            <p v-if="latestApplyAssist.error_message" class="error-text">{{ latestApplyAssist.error_message }}</p> <!-- 阻塞或失败原因 -->
            <div class="apply-actions"> <!-- 打招呼语后续操作区 -->
              <el-button data-test="copy-greeting" @click="copyGreeting">复制</el-button> <!-- 复制打招呼语按钮 -->
              <el-button data-test="mark-applied" :loading="markingApplied" @click="handleMarkApplied">标记已投递</el-button> <!-- 标记已投递按钮 -->
            </div> <!-- 打招呼语后续操作区结束 -->
          </div> <!-- 打招呼语展示区结束 -->
        </section> <!-- BOSS 半自动投递辅助面板结束 -->
        <el-empty v-if="!latestMatch" description="暂无匹配结果"> <!-- 匹配报告空状态 -->
          <div class="empty-actions"> <!-- 空状态操作区 -->
            <el-button type="primary" :icon="MagicStick" :loading="matching" @click="handleMatch">匹配当前简历</el-button> <!-- 首次匹配按钮 -->
            <el-button :icon="DocumentAdd" :loading="customizing" @click="handleCustomizeResume">定制简历</el-button> <!-- 首次定制简历按钮 -->
          </div> <!-- 空状态操作区结束 -->
        </el-empty> <!-- 匹配报告空状态结束 -->
        <article v-else class="match-card"> <!-- 匹配报告内容 -->
          <section class="score-card"> <!-- 匹配分数卡片 -->
            <div class="score-ring"> <!-- 匹配分数圆环区域 -->
              <el-progress type="dashboard" :percentage="currentScore" :stroke-width="10" :status="scoreStatus" /> <!-- 匹配分数仪表盘 -->
              <span>匹配分数</span> <!-- 匹配分数说明 -->
            </div> <!-- 匹配分数圆环区域结束 -->
            <div class="grade-card"> <!-- 匹配等级区域 -->
              <small>匹配等级</small> <!-- 匹配等级标签 -->
              <strong>{{ currentGrade }}</strong> <!-- 匹配等级值 -->
              <span>{{ currentScore >= 75 ? '良好匹配' : currentScore >= 60 ? '存在提升空间' : '匹配度较低' }}</span> <!-- 匹配等级说明 -->
            </div> <!-- 匹配等级区域结束 -->
          </section> <!-- 匹配分数卡片结束 -->
          <section class="summary-card"> <!-- 匹配总结卡片 -->
            <h3>匹配总结</h3> <!-- 匹配总结标题 -->
            <p>{{ latestMatch.match_summary }}</p> <!-- 匹配总结正文 -->
          </section> <!-- 匹配总结卡片结束 -->
          <section class="report-card success"> <!-- 已匹配优势卡片 -->
            <h3>已匹配优势</h3> <!-- 已匹配优势标题 -->
            <ul><li v-for="(item, index) in latestMatch.strengths" :key="`strength-${index}`">{{ item }}</li></ul> <!-- 已匹配优势列表 -->
          </section> <!-- 已匹配优势卡片结束 -->
          <section class="report-card warning"> <!-- 风险缺口卡片 -->
            <h3>风险缺口</h3> <!-- 风险缺口标题 -->
            <ul><li v-for="(item, index) in latestMatch.risks" :key="`risk-${index}`">{{ item }}</li></ul> <!-- 风险缺口列表 -->
          </section> <!-- 风险缺口卡片结束 -->
          <section class="report-card advice"> <!-- 简历改写建议卡片 -->
            <h3>简历改写建议</h3> <!-- 简历改写建议标题 -->
            <ol><li v-for="(item, index) in latestMatch.rewrite_suggestions" :key="`suggestion-${index}`">{{ item }}</li></ol> <!-- 简历改写建议列表 -->
          </section> <!-- 简历改写建议卡片结束 -->
          <footer class="match-actions"> <!-- 匹配报告操作区 -->
            <el-button type="primary" :icon="MagicStick" :loading="matching" @click="handleMatch">匹配当前简历</el-button> <!-- 重新匹配按钮 -->
            <el-button :icon="Clock" @click="openMatchHistory">查看匹配历史</el-button> <!-- 查看匹配历史按钮 -->
            <el-button :icon="DocumentAdd" :loading="customizing" @click="handleCustomizeResume">定制简历</el-button> <!-- 创建岗位定制简历按钮 -->
          </footer> <!-- 匹配报告操作区结束 -->
        </article> <!-- 匹配报告内容结束 -->
      </aside> <!-- 简历匹配报告栏结束 -->
    </main> <!-- 三栏工作台布局结束 -->
    <el-dialog v-model="historyVisible" title="简历匹配历史" width="680px"> <!-- 匹配历史弹窗 -->
      <div class="history-list"> <!-- 匹配历史列表 -->
        <article v-for="item in matchHistory" :key="item.id" class="history-item"> <!-- 单条匹配历史 -->
          <div><strong>{{ item.score }} 分 · {{ item.grade }}</strong><span>{{ formatDate(item.created_at) }}</span></div> <!-- 历史分数和时间 -->
          <p>{{ item.match_summary }}</p> <!-- 历史匹配总结 -->
        </article> <!-- 单条匹配历史结束 -->
      </div> <!-- 匹配历史列表结束 -->
    </el-dialog> <!-- 匹配历史弹窗结束 -->
  </section> <!-- 岗位工作台根容器结束 -->
</template> <!-- 页面模板结束 -->

<style scoped> /* 当前页面样式开始 */
.jobs-page { min-height: 100%; background: var(--cp-panel); } /* 页面根容器样式 */
.page-alert { margin: 12px; } /* 页面错误提示样式 */
.workbench-grid { min-height: calc(100vh - 72px); display: grid; grid-template-columns: minmax(280px, 0.86fr) minmax(360px, 1.2fr) minmax(320px, 1fr); background: var(--cp-panel); } /* 三栏工作台布局 */
.workbench-column { min-width: 0; min-height: 0; padding: 0 18px 18px; border-right: 1px solid var(--cp-line); background: var(--cp-panel); } /* 工作台栏基础样式 */
.workbench-column:last-child { border-right: 0; } /* 最后一栏去掉右边框 */
.column-header { position: sticky; top: 0; z-index: 5; min-height: 58px; display: flex; align-items: center; justify-content: space-between; gap: 12px; border-bottom: 1px solid var(--cp-line); background: rgb(255 255 255 / 97%); } /* 栏头部样式 */
.column-header h1 { margin: 0; font-size: 17px; color: var(--cp-text); } /* 栏标题样式 */
.column-header > span { color: var(--cp-muted); font-size: 12px; white-space: nowrap; } /* 栏头部辅助文字 */
.column-header select { height: 34px; padding: 0 30px 0 10px; border: 1px solid var(--cp-line); border-radius: 6px; outline: 0; color: var(--cp-text); background: var(--cp-panel); } /* 排序选择器样式 */
.job-scroll { height: calc(100vh - 148px); padding-top: 12px; } /* 岗位列表滚动区域 */
.job-card { width: calc(100% - 8px); margin: 0 8px 10px 0; padding: 14px; text-align: left; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); color: var(--cp-text); background: var(--cp-panel); cursor: pointer; transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease; } /* 岗位卡片样式 */
.job-card:hover { border-color: var(--cp-teal); box-shadow: 0 5px 16px rgb(15 159 154 / 8%); } /* 岗位卡片悬停样式 */
.job-card.active { border-color: var(--cp-teal); background: var(--cp-teal-soft); box-shadow: inset 0 0 0 1px rgb(15 159 154 / 10%); } /* 选中岗位卡片样式 */
.job-card-title { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: start; } /* 岗位卡片标题行 */
.job-card-title strong { font-size: 16px; line-height: 1.4; } /* 岗位名称样式 */
.job-card-title em { color: var(--cp-teal); font-style: normal; font-weight: 700; white-space: nowrap; } /* 岗位薪资样式 */
.company-name { display: block; margin-top: 7px; color: var(--cp-muted); } /* 公司名称样式 */
.job-card small { display: block; margin-top: 8px; color: var(--cp-muted); } /* 岗位元信息样式 */
.job-card-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; } /* 岗位标签行 */
.job-card-tags span { padding: 3px 8px; border-radius: 5px; color: var(--cp-muted); background: #f1f5f9; font-size: 12px; } /* 岗位标签样式 */
.job-card-tags .match-tag { color: var(--cp-green); background: var(--cp-green-soft); font-weight: 700; } /* AI 评分标签样式 */
.job-detail-panel, .match-panel { max-height: calc(100vh - 72px); overflow-y: auto; } /* 详情和报告栏滚动样式 */
.detail-card { padding-top: 18px; } /* 岗位详情内容样式 */
.detail-title-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 16px; align-items: start; } /* 岗位标题区域布局 */
.detail-title-row h2 { margin: 0 0 8px; color: var(--cp-text); font-size: 24px; line-height: 1.3; overflow-wrap: anywhere; } /* 岗位标题样式 */
.detail-title-row p { margin: 0; color: var(--cp-muted); } /* 公司名称样式 */
.detail-title-row > strong { color: var(--cp-teal); font-size: 19px; white-space: nowrap; } /* 详情薪资样式 */
.meta-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; } /* 岗位标签行样式 */
.meta-row.secondary { margin-top: 8px; } /* 岗位补充标签行样式 */
.detail-divider { height: 1px; margin: 18px 0; background: var(--cp-line); } /* 详情分割线样式 */
.detail-card h3 { margin: 0 0 10px; font-size: 15px; color: var(--cp-text); } /* 详情小标题样式 */
.description { margin: 0; white-space: pre-wrap; color: var(--cp-text); font-size: 14px; line-height: 1.8; overflow-wrap: anywhere; } /* 职位描述正文样式 */
.source-list { display: grid; gap: 10px; margin: 0; } /* 岗位来源列表样式 */
.source-list > div { display: grid; grid-template-columns: 76px minmax(0, 1fr); gap: 10px; } /* 岗位来源单行布局 */
.source-list dt { font-weight: 700; } /* 岗位来源标签样式 */
.source-list dd { margin: 0; color: var(--cp-muted); overflow-wrap: anywhere; } /* 岗位来源内容样式 */
.source-list a { color: var(--cp-blue); } /* 岗位链接样式 */
.detail-footer { display: flex; justify-content: space-between; gap: 12px; margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--cp-line); color: var(--cp-faint); font-size: 12px; } /* 岗位时间信息样式 */
.apply-assist-card { display: grid; gap: 10px; margin-top: 14px; padding: 14px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel-soft); } /* BOSS 投递辅助面板样式 */
.apply-assist-card h2 { margin: 0; color: var(--cp-text); font-size: 15px; } /* 投递辅助标题样式 */
.apply-actions { display: flex; flex-wrap: wrap; gap: 8px; } /* 投递辅助按钮组布局 */
.greeting-box { display: grid; gap: 8px; padding: 12px; border: 1px solid #caebdc; border-radius: 6px; background: #fff; } /* 打招呼语展示区样式 */
.greeting-box small { color: var(--cp-muted); } /* 辅助状态文字样式 */
.greeting-box p { margin: 0; color: var(--cp-text); line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; } /* 打招呼语正文样式 */
.muted-text { margin: 0; color: var(--cp-muted); line-height: 1.6; } /* 弱提示文字样式 */
.error-text { color: var(--cp-red) !important; } /* 投递辅助错误文字样式 */
.match-card { display: grid; gap: 14px; padding-top: 14px; } /* 匹配报告内容布局 */
.score-card { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 14px; } /* 匹配分数卡片布局 */
.score-ring, .grade-card { min-height: 132px; display: grid; place-items: center; align-content: center; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel); } /* 分数和等级卡片样式 */
.score-ring { position: relative; } /* 分数圆环定位容器 */
.score-ring > span { margin-top: -22px; color: var(--cp-muted); font-size: 12px; } /* 匹配分数说明样式 */
.grade-card { justify-items: start; padding: 16px; } /* 匹配等级卡片布局 */
.grade-card small { color: var(--cp-muted); } /* 匹配等级标签样式 */
.grade-card strong { margin: 6px 0; color: var(--cp-green); font-size: 40px; line-height: 1; } /* 匹配等级值样式 */
.grade-card span { color: var(--cp-text); } /* 匹配等级说明样式 */
.summary-card, .report-card { padding: 14px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); } /* 报告区块基础样式 */
.summary-card h3, .report-card h3 { margin: 0 0 8px; font-size: 14px; } /* 报告区块标题样式 */
.summary-card p { margin: 0; color: var(--cp-text); line-height: 1.65; } /* 匹配总结正文样式 */
.report-card ul, .report-card ol { display: grid; gap: 6px; margin: 0; padding-left: 20px; line-height: 1.55; } /* 报告列表布局 */
.report-card.success { border-color: #ccebdc; background: #f7fcf9; } /* 优势卡片样式 */
.report-card.success h3, .report-card.success li { color: var(--cp-green); } /* 优势卡片文字样式 */
.report-card.warning { border-color: #f6d7b8; background: #fffaf5; } /* 风险卡片样式 */
.report-card.warning h3, .report-card.warning li { color: var(--cp-orange); } /* 风险卡片文字样式 */
.report-card.advice { border-color: #d8e7fa; background: #f8fbff; } /* 建议卡片样式 */
.report-card.advice h3, .report-card.advice li { color: var(--cp-blue); } /* 建议卡片文字样式 */
.match-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; padding-top: 4px; } /* 匹配报告操作区布局 */
.empty-actions { display: grid; gap: 10px; } /* 空状态操作区布局 */
.empty-actions .el-button { width: 100%; margin: 0; } /* 空状态按钮样式 */
.match-actions .el-button { width: 100%; margin: 0; } /* 匹配报告按钮样式 */
.history-list { display: grid; gap: 10px; max-height: 520px; overflow: auto; } /* 匹配历史列表样式 */
.history-item { padding: 14px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); } /* 单条匹配历史样式 */
.history-item > div { display: flex; justify-content: space-between; gap: 12px; } /* 历史记录头部布局 */
.history-item strong { color: var(--cp-teal-dark); } /* 历史记录分数样式 */
.history-item span { color: var(--cp-muted); } /* 历史记录时间样式 */
.history-item p { margin: 8px 0 0; color: var(--cp-text); line-height: 1.6; } /* 历史记录总结样式 */
@media (max-width: 1360px) { .workbench-grid { grid-template-columns: minmax(270px, 0.85fr) minmax(350px, 1.15fr) minmax(300px, 1fr); } .workbench-column { padding-inline: 14px; } .score-card { grid-template-columns: 130px minmax(0, 1fr); } } /* 窄桌面工作台适配 */
@media (max-width: 1180px) { .workbench-grid { grid-template-columns: minmax(260px, 0.95fr) minmax(360px, 1.25fr); } .match-panel { grid-column: 1 / -1; max-height: none; border-top: 1px solid var(--cp-line); } .match-card { grid-template-columns: repeat(2, minmax(0, 1fr)); } .score-card, .summary-card, .match-actions { grid-column: 1 / -1; } .report-card.advice { grid-column: 1 / -1; } } /* 中等屏幕下报告栏下移为第二行 */
@media (max-width: 900px) { .workbench-grid { min-height: auto; grid-template-columns: 1fr; } .workbench-column { min-height: auto; padding: 0 14px 16px; border-right: 0; border-bottom: 1px solid var(--cp-line); } .workbench-column:last-child { border-bottom: 0; } .column-header { min-height: 52px; } .job-scroll { height: auto; max-height: 420px; padding-bottom: 8px; } .job-detail-panel, .match-panel { max-height: none; overflow: visible; } .match-card { grid-template-columns: 1fr; } .report-card.advice { grid-column: auto; } } /* 平板宽度下三栏改为单列堆叠 */
@media (max-width: 640px) { .column-header { flex-wrap: wrap; align-content: center; padding: 8px 0; } .column-header h1 { width: 100%; } .column-header select { width: 100%; } .job-card-title, .detail-title-row, .score-card, .match-actions { grid-template-columns: 1fr; } .job-card-title em, .detail-title-row > strong { text-align: left; } .source-list > div { grid-template-columns: 1fr; } .detail-footer { flex-direction: column; } .score-ring, .grade-card { min-height: 120px; } } /* 手机宽度下压缩卡片内部布局 */
</style> <!-- 当前页面样式结束 -->
