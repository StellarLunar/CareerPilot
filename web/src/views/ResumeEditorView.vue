<script setup lang="ts"> // 使用 Vue setup 语法并启用 TypeScript
import { computed, onMounted, ref, watch } from 'vue' // 导入响应式、计算属性、挂载和监听能力
import { useRoute, useRouter } from 'vue-router' // 导入当前路由和路由跳转能力
import { ElMessage } from 'element-plus' // 导入 Element Plus 消息提示
import { ArrowLeft, DocumentChecked, Download, MagicStick, Monitor, Promotion, Refresh, View } from '@element-plus/icons-vue' // 导入页面按钮图标
import { getAiConfig, polishResumeSection } from '@/api/ai' // 导入 AI 配置检查和简历润色接口
import { getJob } from '@/api/jobs' // 导入岗位详情接口
import { getResume, updateResume } from '@/api/resumes' // 导入简历详情和保存接口
import type { AiConfig, Job, Resume, ResumeSectionPolishResult } from '@/api/types' // 导入页面需要的数据类型

const route = useRoute() // 获取当前路由对象
const router = useRouter() // 获取路由跳转对象
const resume = ref<Resume | null>(null) // 保存当前正在编辑的简历详情
const targetJob = ref<Job | null>(null) // 保存当前简历绑定的目标岗位
const aiConfig = ref<AiConfig | null>(null) // 保存 AI 配置状态
const loading = ref(false) // 控制页面初始加载状态
const saving = ref(false) // 控制保存按钮加载状态
const previewVisible = ref(false) // 控制右侧实时预览抽屉显示状态
const polishing = ref(false) // 控制 AI 润色按钮加载状态
const resumeContentTextarea = ref<HTMLTextAreaElement | null>(null) // 保存 Markdown 编辑框 DOM 引用
const polishPreview = ref<ResumeSectionPolishResult | null>(null) // 保存最近一次 AI 润色预览结果
const polishSelection = ref({ start: 0, end: 0 }) // 保存发起润色时的选区位置
const errorMessage = ref('') // 保存页面级错误信息
const lastSavedAt = ref('') // 保存最近一次成功保存的时间
const form = ref({ name: '', content: '', content_format: 'markdown', source: 'manual', notes: '' }) // 保存简历编辑表单

const resumeId = computed(() => Number(route.params.resumeId || 0)) // 从路由参数中计算当前简历 ID
const pageTitle = computed(() => resume.value?.version_name || form.value.name || '岗位定制简历') // 计算页面顶部显示的简历标题
const aiReady = computed(() => aiConfig.value?.ready === true) // 判断 AI 是否已经完成配置
const contentLength = computed(() => form.value.content.length) // 计算简历正文字符数量
const jobMeta = computed(() => [targetJob.value?.salary, targetJob.value?.city, targetJob.value?.experience, targetJob.value?.education, targetJob.value?.company_size].filter((item): item is string => Boolean(item))) // 计算岗位核心标签
const jobKeywords = computed(() => extractJobKeywords(targetJob.value)) // 计算 JD 中可用于改简历的关键词
const previewHtml = computed(() => renderMarkdown(form.value.content)) // 把 Markdown 简历转换为预览 HTML
const assistantCards = computed(() => buildAssistantCards()) // 计算右侧 AI 辅助建议卡片

onMounted(() => { // 页面挂载后执行
  void loadPage() // 加载简历、岗位和 AI 状态
}) // 页面挂载逻辑结束

watch(resumeId, () => { // 监听路由里的简历 ID 变化
  void loadPage() // 重新加载页面数据
}) // 路由简历 ID 监听结束

async function loadPage() { // 定义页面数据加载函数
  if (!resumeId.value) { // 判断路由里是否缺少简历 ID
    errorMessage.value = '缺少要编辑的简历 ID' // 设置可读错误信息
    return // 结束加载流程
  } // 简历 ID 校验结束
  loading.value = true // 开启页面加载状态
  errorMessage.value = '' // 清空旧错误信息
  try { // 开始请求页面数据
    const [resumeData, aiData] = await Promise.all([getResume(resumeId.value), getAiConfig().catch(() => null)]) // 并行读取简历详情和 AI 配置
    resume.value = resumeData // 保存简历详情
    aiConfig.value = aiData // 保存 AI 配置状态
    form.value = { name: resumeData.name, content: resumeData.content, content_format: resumeData.content_format, source: resumeData.source, notes: resumeData.notes || '' } // 同步表单数据
    if (resumeData.target_job_id) await loadTargetJob(resumeData.target_job_id) // 如果简历绑定了岗位，则读取岗位详情
  } catch (error) { // 捕获加载异常
    errorMessage.value = error instanceof Error ? error.message : '简历定制工作台加载失败' // 设置页面错误信息
  } finally { // 无论成功失败都执行
    loading.value = false // 关闭页面加载状态
  } // 页面加载流程结束
} // 页面数据加载函数结束

async function loadTargetJob(jobId: number) { // 定义目标岗位加载函数
  try { // 开始读取岗位详情
    targetJob.value = await getJob(jobId) // 请求后端岗位详情
  } catch { // 捕获岗位读取异常
    targetJob.value = null // 读取失败时清空目标岗位
  } // 岗位读取流程结束
} // 目标岗位加载函数结束

async function saveResume() { // 定义保存简历函数
  if (!resume.value) return // 没有简历详情时直接结束
  if (!form.value.name.trim()) { // 判断简历名称是否为空
    ElMessage.warning('简历名称不能为空') // 提示名称必填
    return // 阻止保存
  } // 简历名称校验结束
  if (!form.value.content.trim()) { // 判断简历正文是否为空
    ElMessage.warning('简历内容不能为空') // 提示正文必填
    return // 阻止保存
  } // 简历正文校验结束
  saving.value = true // 开启保存状态
  try { // 开始调用保存接口
    const updated = await updateResume(resume.value.id, { name: form.value.name, content: form.value.content, content_format: form.value.content_format, source: form.value.source, notes: form.value.notes || null }) // 保存简历正文和基础信息
    resume.value = updated // 保存后同步最新简历详情
    lastSavedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false }) // 记录本次保存时间
    ElMessage.success('简历已保存') // 提示保存成功
  } catch (error) { // 捕获保存异常
    ElMessage.error(error instanceof Error ? error.message : '简历保存失败') // 提示保存失败原因
  } finally { // 无论成功失败都执行
    saving.value = false // 关闭保存状态
  } // 保存流程结束
} // 保存简历函数结束

function backToJobs() { // 定义返回岗位工作台函数
  void router.push(targetJob.value ? { name: 'jobs', query: { jobId: String(targetJob.value.id) } } : { name: 'jobs' }) // 有绑定岗位时带上岗位 ID 返回
} // 返回岗位工作台函数结束

function backToResumes() { // 定义返回简历库函数
  void router.push({ name: 'resumes' }) // 跳转到简历库
} // 返回简历库函数结束

function openPreview() { // 定义打开预览函数
  previewVisible.value = true // 显示右侧实时预览抽屉
} // 打开预览函数结束

function exportPdfLater() { // 定义导出 PDF 占位函数
  ElMessage.info('PDF 导出下一步再接入，现在先保证编辑和预览闭环') // 提示当前版本范围
} // 导出 PDF 占位函数结束

async function polishSelectedText() { // 定义 AI 润色选中段落函数
  if (!resume.value) { // 判断是否已经加载简历
    ElMessage.warning('请先等待简历加载完成') // 提示等待页面数据
    return // 阻止继续操作
  } // 简历加载校验结束
  if (!aiReady.value) { // 判断 AI 是否就绪
    ElMessage.warning('AI 还没有就绪，请先检查配置') // 提示检查 AI 配置
    return // 阻止继续操作
  } // AI 状态校验结束
  const textarea = resumeContentTextarea.value // 读取 Markdown 编辑框 DOM
  if (!textarea) { // 判断编辑框是否存在
    ElMessage.warning('没有找到简历编辑框') // 提示页面状态异常
    return // 阻止继续操作
  } // 编辑框校验结束
  const start = textarea.selectionStart // 读取选区起点
  const end = textarea.selectionEnd // 读取选区终点
  const selectedText = form.value.content.slice(start, end).trim() // 读取并清理选中文字
  if (!selectedText) { // 判断是否没有选中文字
    ElMessage.warning('请先在简历正文中选中要润色的段落') // 提示用户选择文本
    return // 阻止继续操作
  } // 选中文字校验结束
  polishSelection.value = { start, end } // 保存当前选区，供后续应用结果时替换
  polishing.value = true // 开启 AI 润色加载状态
  try { // 开始请求 AI 润色
    polishPreview.value = await polishResumeSection(resume.value.id, { selected_text: selectedText, action: 'polish' }) // 调用后端润色接口
    ElMessage.success('AI 润色预览已生成') // 提示预览生成成功
  } catch (error) { // 捕获润色异常
    ElMessage.error(error instanceof Error ? error.message : 'AI 润色失败') // 提示失败原因
  } finally { // 无论成功失败都执行
    polishing.value = false // 关闭 AI 润色加载状态
  } // AI 润色流程结束
} // AI 润色选中段落函数结束


function applyPolishPreview() { // 定义应用 AI 润色结果函数
  if (!polishPreview.value) return // 没有润色结果时直接结束
  const { start, end } = polishSelection.value // 读取保存的选区位置
  form.value.content = form.value.content.slice(0, start) + polishPreview.value.polished_text + form.value.content.slice(end) // 用润色文本替换原选区
  polishPreview.value = null // 清空已应用的润色预览
  ElMessage.success('已应用 AI 润色结果，请记得保存简历') // 提示用户保存
} // 应用 AI 润色结果函数结束

function clearPolishPreview() { // 定义清空 AI 润色预览函数
  polishPreview.value = null // 清空润色预览
} // 清空 AI 润色预览函数结束


function insertSuggestion(content: string) { // 定义插入建议函数
  form.value.content = (form.value.content.trim() + '\n\n' + content).trim() // 把建议追加到 Markdown 正文末尾
  ElMessage.success('已把建议追加到简历正文末尾') // 提示插入完成
} // 插入建议函数结束

function buildAssistantCards() { // 定义右侧 AI 辅助建议生成函数
  return [ // 返回右侧建议卡片列表
    { title: '先对齐 JD 关键词', tone: 'green', items: jobKeywords.value.slice(0, 5) }, // 第一张卡片展示岗位关键词
    { title: '建议强化表达', tone: 'blue', items: ['把项目经历写成「动作 + 技术 + 结果」', '补充和目标岗位相关的接口联调、组件化、性能优化细节', '能量化的地方尽量写数字，例如接口数量、页面数量、响应时间'] }, // 第二张卡片展示表达建议
    { title: '保存前检查', tone: 'orange', items: ['岗位要求里出现的技术栈，简历中至少要有对应证据', '不要只堆关键词，要绑定到项目或实习经历', '针对销售、运营、前端等不同岗位保留不同版本'] }, // 第三张卡片展示保存检查
  ] // 建议卡片列表结束
} // 右侧 AI 辅助建议生成函数结束

function extractJobKeywords(job: Job | null) { // 定义从岗位中提取关键词的函数
  if (!job) return ['先选择绑定岗位', '再围绕 JD 修改简历'] // 没有岗位时返回兜底提示
  const source = [job.title, job.industry, job.description].filter(Boolean).join(' ').toLowerCase() // 拼接可分析的岗位文本
  const candidates = ['Vue', 'React', 'TypeScript', 'JavaScript', 'Axios', 'Element Plus', 'REST API', '组件化', '性能优化', '移动端', '沟通协作', '客户需求', '技术支持'] // 定义第一版关键词候选池
  const matched = candidates.filter((keyword) => source.includes(keyword.toLowerCase())) // 筛选 JD 中出现过的关键词
  return matched.length > 0 ? matched : ['项目成果', '技术栈匹配', '业务理解', '沟通协作'] // 有命中时返回命中项，否则返回通用改写方向
} // 关键词提取函数结束

function renderMarkdown(markdown: string) { // 定义 Markdown 转 HTML 函数
  const lines = markdown.split(/\r?\n/) // 按行拆分 Markdown 文本
  const html: string[] = [] // 创建 HTML 片段列表
  let listOpen = false // 记录当前是否处于无序列表中
  for (const rawLine of lines) { // 遍历每一行 Markdown
    const line = rawLine.trim() // 清理当前行首尾空白
    if (!line) { // 判断当前行是否为空行
      if (listOpen) { html.push('</ul>'); listOpen = false } // 空行时关闭未结束的列表
      html.push('<div class="preview-gap"></div>') // 插入预览间距
      continue // 处理下一行
    } // 空行处理结束
    if (line.startsWith('# ')) { // 判断是否一级标题
      if (listOpen) { html.push('</ul>'); listOpen = false } // 标题前关闭未结束的列表
      html.push('<h1>' + inlineMarkdown(line.slice(2)) + '</h1>') // 输出一级标题
      continue // 处理下一行
    } // 一级标题处理结束
    if (line.startsWith('## ')) { // 判断是否二级标题
      if (listOpen) { html.push('</ul>'); listOpen = false } // 标题前关闭未结束的列表
      html.push('<h2>' + inlineMarkdown(line.slice(3)) + '</h2>') // 输出二级标题
      continue // 处理下一行
    } // 二级标题处理结束
    if (line.startsWith('**') && line.endsWith('**')) { // 判断是否整行加粗标题
      if (listOpen) { html.push('</ul>'); listOpen = false } // 标题前关闭未结束的列表
      html.push('<h3>' + inlineMarkdown(line) + '</h3>') // 输出三级标题
      continue // 处理下一行
    } // 加粗标题处理结束
    if (line.startsWith('- ')) { // 判断是否无序列表项
      if (!listOpen) { html.push('<ul>'); listOpen = true } // 如果列表未打开则打开列表
      html.push('<li>' + inlineMarkdown(line.slice(2)) + '</li>') // 输出列表项
      continue // 处理下一行
    } // 无序列表处理结束
    if (listOpen) { html.push('</ul>'); listOpen = false } // 普通段落前关闭未结束的列表
    html.push('<p>' + inlineMarkdown(line) + '</p>') // 输出普通段落
  } // Markdown 行遍历结束
  if (listOpen) html.push('</ul>') // 如果最后仍处于列表中则关闭列表
  return html.join('') // 返回拼接后的 HTML
} // Markdown 转 HTML 函数结束

function inlineMarkdown(value: string) { // 定义行内 Markdown 渲染函数
  return escapeHtml(value).replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // 渲染加粗文本
} // 行内 Markdown 渲染函数结束

function escapeHtml(value: string) { // 定义 HTML 转义函数
  return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;') // 转义常见 HTML 特殊字符
} // HTML 转义函数结束

function safeText(value?: string | null, fallback = '-') { // 定义安全文本函数
  return value && value.trim().length > 0 ? value : fallback // 有内容时返回原文，否则返回兜底文本
} // 安全文本函数结束
</script> <!-- 脚本区域结束 -->

<template> <!-- 页面模板开始 -->
  <section class="resume-editor-page"> <!-- 简历定制工作台根容器 -->
    <header class="editor-topbar"> <!-- 顶部工具栏 -->
      <button class="ghost-button" type="button" @click="backToJobs"> <!-- 返回岗位按钮 -->
        <el-icon><ArrowLeft /></el-icon> <!-- 返回图标 -->
        <span>返回岗位</span> <!-- 返回按钮文字 -->
      </button> <!-- 返回岗位按钮结束 -->
      <div class="brand-area"> <!-- 品牌和页面标题区域 -->
        <span class="brand-mark">C</span> <!-- 品牌标记 -->
        <div> <!-- 标题文字容器 -->
          <small>CareerPilot / 简历库 / 简历定制工作台</small> <!-- 面包屑文字 -->
          <strong>{{ pageTitle }}</strong> <!-- 当前简历标题 -->
        </div> <!-- 标题文字容器结束 -->
      </div> <!-- 品牌和页面标题区域结束 -->
      <div class="context-pills"> <!-- 顶部上下文标签 -->
        <span>简历 ID：{{ resumeId }}</span> <!-- 简历 ID 标签 -->
        <span>岗位 ID：{{ targetJob?.id || '-' }}</span> <!-- 岗位 ID 标签 -->
        <span :class="{ ready: aiReady }">DeepSeek {{ aiReady ? '已连接' : '未就绪' }}</span> <!-- AI 状态标签 -->
      </div> <!-- 顶部上下文标签结束 -->
      <nav class="editor-actions"> <!-- 顶部操作按钮区 -->
        <el-button :icon="DocumentChecked" @click="backToResumes">简历库</el-button> <!-- 返回简历库按钮 -->
        <el-button :icon="View" @click="openPreview">打开预览</el-button> <!-- 打开预览按钮 -->
        <el-button :icon="Download" @click="exportPdfLater">导出 PDF</el-button> <!-- 导出 PDF 占位按钮 -->
        <el-button type="primary" :icon="DocumentChecked" :loading="saving" @click="saveResume">保存</el-button> <!-- 保存简历按钮 -->
      </nav> <!-- 顶部操作按钮区结束 -->
    </header> <!-- 顶部工具栏结束 -->

    <el-alert v-if="errorMessage" class="page-alert" type="error" :title="errorMessage" show-icon /> <!-- 页面错误提示 -->

    <main v-loading="loading" class="editor-grid"> <!-- 三栏编辑工作区 -->
      <aside class="panel jd-panel"> <!-- 岗位 JD 对照栏 -->
        <div class="panel-heading"> <!-- 面板标题区 -->
          <div> <!-- 标题文字容器 -->
            <small>目标岗位</small> <!-- 面板副标题 -->
            <h1>岗位 JD 对照</h1> <!-- 面板标题 -->
          </div> <!-- 标题文字容器结束 -->
          <el-icon><Promotion /></el-icon> <!-- 岗位图标 -->
        </div> <!-- 面板标题区结束 -->
        <el-empty v-if="!targetJob" description="这份简历暂未绑定岗位" /> <!-- 未绑定岗位空状态 -->
        <article v-else class="job-card"> <!-- 岗位信息卡片 -->
          <h2>{{ safeText(targetJob.title, '未命名岗位') }}</h2> <!-- 岗位标题 -->
          <p>{{ safeText(targetJob.company, '未知公司') }}</p> <!-- 公司名称 -->
          <div class="job-meta"> <!-- 岗位标签区 -->
            <span v-for="item in jobMeta" :key="item">{{ item }}</span> <!-- 岗位标签 -->
          </div> <!-- 岗位标签区结束 -->
          <section class="keyword-box"> <!-- JD 关键词区域 -->
            <strong>建议对齐关键词</strong> <!-- 关键词标题 -->
            <div> <!-- 关键词标签列表 -->
              <button v-for="item in jobKeywords" :key="item" type="button" @click="insertSuggestion('- 补充与 ' + item + ' 相关的项目证据。')">{{ item }}</button> <!-- 关键词插入按钮 -->
            </div> <!-- 关键词标签列表结束 -->
          </section> <!-- JD 关键词区域结束 -->
          <section class="jd-content"> <!-- JD 正文区域 -->
            <h3>职位描述</h3> <!-- 职位描述标题 -->
            <p>{{ safeText(targetJob.description, '暂无职位描述') }}</p> <!-- 职位描述正文 -->
          </section> <!-- JD 正文区域结束 -->
        </article> <!-- 岗位信息卡片结束 -->
      </aside> <!-- 岗位 JD 对照栏结束 -->

      <section class="panel editor-panel"> <!-- Markdown 编辑栏 -->
        <div class="panel-heading"> <!-- 编辑栏标题区 -->
          <div> <!-- 标题文字容器 -->
            <small>Markdown 简历</small> <!-- 编辑栏副标题 -->
            <h1>边改边保存</h1> <!-- 编辑栏标题 -->
          </div> <!-- 标题文字容器结束 -->
          <span>{{ contentLength }} 字</span> <!-- 字数统计 -->
        </div> <!-- 编辑栏标题区结束 -->
        <label class="field"> <!-- 简历名称字段 -->
          <span>简历名称</span> <!-- 字段标题 -->
          <input v-model="form.name" type="text" placeholder="请输入简历名称" /> <!-- 简历名称输入框 -->
        </label> <!-- 简历名称字段结束 -->
        <label class="field editor-field"> <!-- 简历正文字段 -->
          <span>简历正文</span> <!-- 字段标题 -->
          <textarea ref="resumeContentTextarea" v-model="form.content" spellcheck="false" placeholder="在这里编辑你的 Markdown 简历" />
        </label> <!-- 简历正文字段结束 -->
        <footer class="editor-footer"> <!-- 编辑栏底部信息 -->
          <span>{{ lastSavedAt ? '最近保存：' + lastSavedAt : '尚未在本页保存' }}</span> <!-- 保存状态文字 -->
          <div> <!-- 编辑栏底部按钮组 -->
            <el-button :icon="Refresh" @click="loadPage">重新读取</el-button> <!-- 重新读取按钮 -->
            <el-button type="primary" :loading="saving" @click="saveResume">保存修改</el-button> <!-- 保存修改按钮 -->
          </div> <!-- 编辑栏底部按钮组结束 -->
        </footer> <!-- 编辑栏底部信息结束 -->
      </section> <!-- Markdown 编辑栏结束 -->

      <aside class="panel ai-panel"> <!-- AI 辅助建议栏 -->
        <div class="panel-heading"> <!-- AI 面板标题区 -->
          <div> <!-- 标题文字容器 -->
            <small>{{ aiReady ? 'DeepSeek 已就绪' : 'DeepSeek 未就绪' }}</small> <!-- AI 状态副标题 -->
            <h1>AI 辅助修改</h1> <!-- AI 面板标题 -->
          </div> <!-- 标题文字容器结束 -->
          <el-icon><MagicStick /></el-icon> <!-- AI 图标 -->
        </div> <!-- AI 面板标题区结束 -->
        <button class="ai-primary" type="button" :disabled="polishing" @click="polishSelectedText">
          <el-icon><MagicStick /></el-icon> <!-- AI 润色图标 -->
          <span>{{ polishing ? 'AI 润色中...' : 'AI 润色选中段落' }}</span>
        </button> <!-- AI 润色按钮结束 -->

        <section v-if="polishPreview" class="polish-preview-card"> <!-- AI 润色预览卡片 -->
          <div class="polish-preview-head"> <!-- 润色预览头部 -->
            <div> <!-- 标题文字容器 -->
              <small>AI 润色预览</small> <!-- 润色预览副标题 -->
              <h2>确认后应用到正文</h2> <!-- 润色预览标题 -->
            </div> <!-- 标题文字容器结束 -->
            <span>{{ polishPreview.model }}</span> <!-- 模型名称 -->
          </div> <!-- 润色预览头部结束 -->
          <div class="polish-compare"> <!-- 原文和润色结果对比 -->
            <article> <!-- 原文区域 -->
              <strong>原文</strong> <!-- 原文标题 -->
              <p>{{ polishPreview.original_text }}</p> <!-- 原文内容 -->
            </article> <!-- 原文区域结束 -->
            <article> <!-- 润色结果区域 -->
              <strong>润色后</strong> <!-- 润色结果标题 -->
              <p>{{ polishPreview.polished_text }}</p> <!-- 润色结果内容 -->
            </article> <!-- 润色结果区域结束 -->
          </div> <!-- 原文和润色结果对比结束 -->
          <p class="polish-reason">{{ polishPreview.reason }}</p> <!-- 润色理由 -->
          <div v-if="polishPreview.matched_keywords.length" class="polish-keywords"> <!-- 匹配关键词 -->
            <span v-for="item in polishPreview.matched_keywords" :key="item">{{ item }}</span> <!-- 单个关键词 -->
          </div> <!-- 匹配关键词结束 -->
          <footer class="polish-actions"> <!-- 润色预览操作区 -->
            <el-button @click="clearPolishPreview">取消</el-button> <!-- 取消按钮 -->
            <el-button type="primary" @click="applyPolishPreview">应用到正文</el-button> <!-- 应用按钮 -->
          </footer> <!-- 润色预览操作区结束 -->
        </section> <!-- AI 润色预览卡片结束 -->

        <section v-for="card in assistantCards" :key="card.title" class="assistant-card" :class="card.tone"> <!-- 单张 AI 建议卡片 -->
          <h2>{{ card.title }}</h2> <!-- 建议卡片标题 -->
          <ul> <!-- 建议列表 -->
            <li v-for="item in card.items" :key="item">{{ item }}</li> <!-- 建议列表项 -->
          </ul> <!-- 建议列表结束 -->
        </section> <!-- 单张 AI 建议卡片结束 -->
        <section class="preview-mini"> <!-- 预览提示卡片 -->
          <Monitor /> <!-- 预览图标 -->
          <p>预览现在放在抽屉里，编辑区不会被压窄；需要看版式时点右上角“打开预览”。</p> <!-- 预览提示文字 -->
        </section> <!-- 预览提示卡片结束 -->
      </aside> <!-- AI 辅助建议栏结束 -->
    </main> <!-- 三栏编辑工作区结束 -->

    <el-drawer v-model="previewVisible" title="实时预览" size="58%" direction="rtl" class="resume-preview-drawer"> <!-- 简历预览抽屉 -->
      <div class="preview-shell"> <!-- 预览外层容器 -->
        <article class="resume-paper" v-html="previewHtml"></article> <!-- A4 风格预览纸张 -->
      </div> <!-- 预览外层容器结束 -->
    </el-drawer> <!-- 简历预览抽屉结束 -->
  </section> <!-- 简历定制工作台根容器结束 -->
</template> <!-- 页面模板结束 -->

<style scoped> /* 当前页面样式开始 */
.resume-editor-page { min-height: 100vh; display: grid; grid-template-rows: 72px minmax(0, 1fr); color: var(--cp-text); background: var(--cp-bg); } /* 页面整体布局 */
.editor-topbar { position: sticky; top: 0; z-index: 20; display: grid; grid-template-columns: auto minmax(280px, 1fr) auto auto; align-items: center; gap: 14px; padding: 0 22px; border-bottom: 1px solid var(--cp-line); background: rgb(255 255 255 / 98%); box-shadow: 0 1px 12px rgb(15 23 42 / 5%); } /* 顶部工具栏布局 */
.ghost-button { height: 40px; display: inline-flex; align-items: center; gap: 7px; padding: 0 12px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); color: var(--cp-muted); background: var(--cp-panel); cursor: pointer; } /* 返回按钮样式 */
.ghost-button:hover { border-color: var(--cp-teal); color: var(--cp-teal-dark); } /* 返回按钮悬停样式 */
.brand-area { min-width: 0; display: flex; align-items: center; gap: 12px; } /* 品牌标题区域布局 */
.brand-mark { width: 34px; height: 34px; display: grid; place-items: center; border-radius: var(--cp-radius); color: #fff; background: var(--cp-teal); font-size: 22px; font-weight: 900; } /* 品牌标记样式 */
.brand-area div { min-width: 0; display: grid; gap: 2px; } /* 标题文字布局 */
.brand-area small { overflow: hidden; color: var(--cp-muted); text-overflow: ellipsis; white-space: nowrap; } /* 面包屑样式 */
.brand-area strong { overflow: hidden; color: var(--cp-text); font-size: 18px; text-overflow: ellipsis; white-space: nowrap; } /* 页面标题样式 */
.context-pills { display: flex; align-items: center; gap: 8px; } /* 顶部上下文标签布局 */
.context-pills span { padding: 6px 10px; border: 1px solid var(--cp-line); border-radius: 999px; color: var(--cp-muted); background: var(--cp-panel-soft); font-size: 12px; white-space: nowrap; } /* 顶部上下文标签样式 */
.context-pills span.ready { color: var(--cp-green); background: var(--cp-green-soft); border-color: #caebdc; } /* AI 就绪标签样式 */
.editor-actions { display: flex; align-items: center; gap: 8px; } /* 顶部操作按钮布局 */
.page-alert { margin: 14px 18px 0; } /* 页面错误提示样式 */
.editor-grid { min-height: 0; display: grid; grid-template-columns: minmax(270px, 0.82fr) minmax(460px, 1.35fr) minmax(280px, 0.9fr); gap: 16px; padding: 16px 18px; overflow: hidden; } /* 三栏编辑区布局 */
.panel { min-width: 0; min-height: 0; display: flex; flex-direction: column; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel); box-shadow: 0 8px 24px rgb(15 23 42 / 5%); } /* 通用面板样式 */
.panel-heading { min-height: 66px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 16px; border-bottom: 1px solid var(--cp-line); } /* 面板头部布局 */
.panel-heading small { color: var(--cp-muted); } /* 面板副标题样式 */
.panel-heading h1 { margin: 3px 0 0; color: var(--cp-text); font-size: 18px; } /* 面板标题样式 */
.panel-heading > .el-icon, .panel-heading > span { color: var(--cp-teal); font-weight: 800; } /* 面板头部右侧强调样式 */
.jd-panel, .ai-panel { overflow: auto; } /* 两侧面板滚动样式 */
.job-card { padding: 16px; } /* 岗位卡片内边距 */
.job-card h2 { margin: 0 0 8px; color: var(--cp-text); font-size: 22px; line-height: 1.35; } /* 岗位标题样式 */
.job-card p { margin: 0; color: var(--cp-muted); line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere; } /* 岗位正文样式 */
.job-meta { display: flex; flex-wrap: wrap; gap: 7px; margin: 14px 0; } /* 岗位标签布局 */
.job-meta span { padding: 4px 9px; border: 1px solid var(--cp-line); border-radius: 6px; color: var(--cp-muted); background: var(--cp-panel-soft); font-size: 12px; } /* 岗位标签样式 */
.keyword-box { margin: 16px 0; padding: 14px; border: 1px solid #caebdc; border-radius: var(--cp-radius); background: var(--cp-green-soft); } /* 关键词区域样式 */
.keyword-box strong { display: block; margin-bottom: 10px; color: var(--cp-green); } /* 关键词标题样式 */
.keyword-box div { display: flex; flex-wrap: wrap; gap: 8px; } /* 关键词按钮列表布局 */
.keyword-box button { padding: 5px 9px; border: 0; border-radius: 999px; color: var(--cp-teal-dark); background: #fff; cursor: pointer; } /* 关键词按钮样式 */
.keyword-box button:hover { box-shadow: inset 0 0 0 1px var(--cp-teal); } /* 关键词按钮悬停样式 */
.jd-content { padding-top: 4px; } /* JD 内容区域样式 */
.jd-content h3 { margin: 0 0 10px; color: var(--cp-text); font-size: 15px; } /* JD 小标题样式 */
.editor-panel { overflow: hidden; } /* 编辑面板隐藏外层溢出 */
.field { display: grid; gap: 7px; padding: 14px 16px 0; } /* 表单字段布局 */
.field span { color: var(--cp-text); font-size: 13px; font-weight: 700; } /* 表单字段标题样式 */
.field input, .field textarea { width: 100%; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); outline: 0; color: var(--cp-text); background: var(--cp-panel-soft); } /* 表单控件基础样式 */
.field input:focus, .field textarea:focus { border-color: var(--cp-teal); background: #fff; box-shadow: 0 0 0 3px rgb(15 159 154 / 10%); } /* 表单控件聚焦样式 */
.field input { height: 40px; padding: 0 12px; } /* 单行输入框样式 */
.editor-field { flex: 1; min-height: 0; grid-template-rows: auto minmax(0, 1fr); align-content: stretch; padding-bottom: 14px; } /* 编辑字段把标题固定在上方并让文本框占满剩余高度 */
.editor-field textarea { min-height: 0; height: 100%; padding: 14px; resize: none; line-height: 1.7; font-family: Consolas, 'Microsoft YaHei', monospace; } /* Markdown 编辑框贴紧标题并填满编辑区域 */
.editor-footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 16px; border-top: 1px solid var(--cp-line); } /* 编辑器底部布局 */
.editor-footer span { color: var(--cp-muted); font-size: 12px; } /* 保存状态文字样式 */
.editor-footer div { display: flex; gap: 8px; } /* 底部按钮组布局 */
.ai-panel { padding-bottom: 14px; } /* AI 面板底部留白 */
.ai-primary { margin: 14px 16px 4px; height: 44px; display: inline-flex; align-items: center; justify-content: center; gap: 8px; border: 0; border-radius: var(--cp-radius); color: #fff; background: linear-gradient(135deg, var(--cp-teal), var(--cp-teal-dark)); cursor: pointer; font-weight: 800; } /* AI 主按钮样式 */
.ai-primary:disabled { cursor: wait; opacity: 0.72; } /* AI 润色中禁用按钮样式 */
.polish-preview-card { margin: 12px 16px 0; padding: 14px; border: 1px solid #caebdc; border-radius: var(--cp-radius); background: #f7fcf9; } /* AI 润色预览卡片样式 */
.polish-preview-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; margin-bottom: 12px; } /* 润色预览头部布局 */
.polish-preview-head small { color: var(--cp-green); font-weight: 700; } /* 润色预览副标题样式 */
.polish-preview-head h2 { margin: 3px 0 0; color: var(--cp-text); font-size: 15px; } /* 润色预览标题样式 */
.polish-preview-head span { padding: 4px 8px; border-radius: 999px; color: var(--cp-green); background: #fff; font-size: 12px; white-space: nowrap; } /* 模型标签样式 */
.polish-compare { display: grid; gap: 10px; } /* 润色前后对比布局 */
.polish-compare article { padding: 10px; border: 1px solid var(--cp-line); border-radius: 6px; background: #fff; } /* 对比文本块样式 */
.polish-compare strong { display: block; margin-bottom: 6px; color: var(--cp-muted); font-size: 12px; } /* 对比文本标题样式 */
.polish-compare p, .polish-reason { margin: 0; color: var(--cp-text); line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; } /* 润色文本和理由样式 */
.polish-reason { margin-top: 10px; color: var(--cp-muted); } /* 润色理由样式 */
.polish-keywords { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; } /* 润色关键词列表布局 */
.polish-keywords span { padding: 4px 8px; border-radius: 999px; color: var(--cp-teal-dark); background: #fff; font-size: 12px; } /* 润色关键词标签样式 */
.polish-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; } /* 润色操作按钮布局 */
.assistant-card { margin: 12px 16px 0; padding: 14px; border: 1px solid var(--cp-line); border-radius: var(--cp-radius); background: var(--cp-panel-soft); } /* AI 建议卡片样式 */
.assistant-card h2 { margin: 0 0 10px; font-size: 15px; } /* AI 建议卡片标题样式 */
.assistant-card ul { display: grid; gap: 7px; margin: 0; padding-left: 18px; line-height: 1.6; } /* AI 建议列表样式 */
.assistant-card.green { border-color: #caebdc; background: #f7fcf9; } /* 绿色建议卡片样式 */
.assistant-card.green h2, .assistant-card.green li { color: var(--cp-green); } /* 绿色建议文字样式 */
.assistant-card.blue { border-color: #d8e7fa; background: #f8fbff; } /* 蓝色建议卡片样式 */
.assistant-card.blue h2, .assistant-card.blue li { color: var(--cp-blue); } /* 蓝色建议文字样式 */
.assistant-card.orange { border-color: #f6d7b8; background: #fffaf5; } /* 橙色建议卡片样式 */
.assistant-card.orange h2, .assistant-card.orange li { color: var(--cp-orange); } /* 橙色建议文字样式 */
.preview-mini { display: grid; gap: 8px; margin: 12px 16px 0; padding: 14px; border: 1px dashed var(--cp-line-strong); border-radius: var(--cp-radius); color: var(--cp-muted); background: #fff; line-height: 1.6; } /* 预览提示卡片样式 */
.preview-mini svg { width: 22px; color: var(--cp-teal); } /* 预览提示图标样式 */
.preview-shell { min-height: 100%; padding: 28px; background: #eef3f8; } /* 抽屉预览背景样式 */
.resume-paper { max-width: 860px; min-height: 1120px; margin: 0 auto; padding: 54px 64px; border-radius: 4px; color: #111827; background: #fff; box-shadow: 0 20px 50px rgb(15 23 42 / 16%); } /* A4 预览纸张样式 */
.resume-paper :deep(h1) { margin: 0 0 18px; font-size: 34px; line-height: 1.2; } /* 预览一级标题样式 */
.resume-paper :deep(h2) { margin: 28px 0 12px; padding-bottom: 8px; border-bottom: 1px solid #e5e7eb; font-size: 22px; } /* 预览二级标题样式 */
.resume-paper :deep(h3) { margin: 16px 0 8px; font-size: 17px; } /* 预览三级标题样式 */
.resume-paper :deep(p), .resume-paper :deep(li) { font-size: 14px; line-height: 1.85; } /* 预览正文样式 */
.resume-paper :deep(ul) { margin: 0 0 8px; padding-left: 20px; } /* 预览列表样式 */
.resume-paper :deep(.preview-gap) { height: 8px; } /* 预览空行间距 */
@media (max-width: 1360px) { .editor-grid { grid-template-columns: minmax(260px, 0.85fr) minmax(420px, 1.35fr); overflow: auto; } .ai-panel { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-content: start; } .ai-panel .panel-heading, .ai-primary, .polish-preview-card, .preview-mini { grid-column: 1 / -1; } } /* 中等桌面下 AI 面板下移 */
@media (max-width: 960px) { .resume-editor-page { grid-template-rows: auto minmax(0, 1fr); } .editor-topbar { grid-template-columns: 1fr; align-items: stretch; padding: 12px; } .context-pills, .editor-actions { flex-wrap: wrap; } .editor-grid { grid-template-columns: 1fr; overflow: auto; } .panel { min-height: 420px; } .ai-panel { display: flex; } } /* 平板宽度下改为单列 */
@media (max-width: 640px) { .editor-actions .el-button { flex: 1; margin: 0; } .editor-footer { align-items: stretch; flex-direction: column; } .editor-footer div { display: grid; grid-template-columns: 1fr 1fr; } .preview-shell { padding: 12px; } .resume-paper { min-height: 900px; padding: 32px 24px; } } /* 手机宽度下压缩按钮和预览 */
</style> <!-- 当前页面样式结束 -->
