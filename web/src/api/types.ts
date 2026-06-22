export interface ApiListResponse<T> { // 定义后端列表响应的通用结构
  items: T[] // 保存列表数据
  count: number // 保存列表数量
} // 通用列表响应结构结束

export interface Job { // 定义岗位数据结构
  id: number // 岗位在 SQLite 中的 ID
  source?: string | null // 岗位来源，例如 boss
  source_job_id?: string | null // 来源平台的岗位 ID
  title?: string | null // 岗位名称
  company?: string | null // 公司名称
  salary?: string | null // 薪资范围
  city?: string | null // 工作城市
  experience?: string | null // 经验要求
  education?: string | null // 学历要求
  company_size?: string | null // 公司规模
  industry?: string | null // 所属行业
  description?: string | null // 岗位完整描述
  job_url?: string | null // 岗位详情链接
  filter_status?: string | null // 规则过滤状态
  filter_reasons?: string | null // 规则过滤原因
  review_status?: string | null // 人工筛选状态
  application_status?: string | null // 投递状态
  applied_at?: string | null // 首次投递时间
  notes?: string | null // 本地备注
  created_at?: string | null // 创建时间
  updated_at?: string | null // 更新时间
  latest_ai_score?: number | null // 最新岗位 AI 评分
  latest_ai_summary?: string | null // 最新岗位 AI 总结
  latest_ai_model?: string | null // 最新岗位 AI 模型
  latest_ai_created_at?: string | null // 最新岗位 AI 评估时间
} // 岗位数据结构结束

export interface JobApplyAssist { // 定义 BOSS 半自动投递辅助记录
  id: number // 辅助记录 ID
  job_id: number // 关联岗位 ID
  resume_id?: number | null // 关联简历 ID
  greeting_text: string // AI 生成的打招呼语
  assist_status: string // 辅助投递状态
  error_message?: string | null // 阻塞或失败原因
  model?: string | null // 生成时使用的 AI 模型
  created_at?: string | null // 创建时间
  updated_at?: string | null // 更新时间
} // BOSS 半自动投递辅助记录结束

export interface BossAssistApplyPayload { // 定义 BOSS 半自动投递辅助请求体
  assist_id: number // 要继续执行的辅助记录 ID
} // BOSS 半自动投递辅助请求体结束

export interface BossAssistApplyResult { // 定义 BOSS 半自动投递辅助响应
  assist_id: number // 辅助记录 ID
  job_id: number // 关联岗位 ID
  assist_status: string // 执行后的辅助状态
  message: string // 给用户展示的执行结果
} // BOSS 半自动投递辅助响应结束

export interface Resume { // 定义简历数据结构
  id: number // 简历在 SQLite 中的 ID
  name: string // 简历名称
  content: string // 简历正文
  content_format: string // 简历正文格式，当前是 markdown
  status: string // 简历状态，active 或 inactive
  source: string // 简历来源，例如 manual
  notes?: string | null // 简历备注
  created_at?: string | null // 创建时间
  updated_at?: string | null // 更新时间
  parent_resume_id?: number | null // 父级简历 ID，用于记录定制简历从哪份基础简历复制
  target_job_id?: number | null // 目标岗位 ID，用于记录这份定制简历绑定的岗位
  target_job_title?: string | null // 目标岗位名称，由简历列表接口关联返回
  target_company?: string | null // 目标公司名称，由简历列表接口关联返回
  resume_type?: string | null // 简历类型，base 表示基础简历，job_custom 表示岗位定制简历
  version_name?: string | null // 版本名称，用于展示岗位定制简历的人类可读名称
} // 简历数据结构结束

export interface ResumePayload { // 定义创建或更新简历时发送给后端的数据
  name: string // 简历名称
  content: string // 简历正文
  content_format: string // 简历正文格式
  source: string // 简历来源
  notes?: string | null // 简历备注
} // 简历提交数据结构结束

export interface DuplicateResumePayload { // 定义复制简历请求体
  name: string // 新版本名称
} // 复制简历请求体结束

export interface DeleteResumeResult { // 定义永久删除简历响应
  deleted: boolean // 是否删除成功
  resume_id: number // 被删除的简历 ID
  deleted_match_count: number // 同时删除的岗位匹配记录数量
  deleted_assist_count: number // 同时删除的投递辅助记录数量
} // 永久删除简历响应结束

export interface ResumeMatch { // 定义简历和岗位匹配结果
  id: number // 匹配记录 ID
  resume_id: number // 简历 ID
  resume_name?: string | null // 简历名称
  job_id: number // 岗位 ID
  model: string // 使用的 AI 模型
  score: number // 匹配分数
  grade: string // 匹配等级
  match_summary: string // 匹配总结
  strengths: string[] // 已匹配优势
  risks: string[] // 风险缺口
  rewrite_suggestions: string[] // 简历改写建议
  created_at?: string | null // 创建时间
} // 简历岗位匹配结果结构结束

export interface ResumeMatchListResponse { // 定义某个岗位的匹配历史响应结构
  job_id: number // 岗位 ID
  count: number // 匹配历史数量
  items: ResumeMatch[] // 匹配历史列表
} // 匹配历史响应结构结束


export interface ResumeSectionPolishRequest { // 定义简历段落润色请求结构
  selected_text: string // 用户在 Markdown 编辑器里选中的原文
  action: 'polish' // 当前只支持润色操作
} // 简历段落润色请求结构结束

export interface ResumeSectionPolishResult { // 定义简历段落润色响应结构
  original_text: string // 原始选中文字
  polished_text: string // AI 润色后的文字
  reason: string // AI 给出的修改理由
  matched_keywords: string[] // 命中的岗位关键词
  model: string // 使用的 AI 模型
} // 简历段落润色响应结构结束


export interface AiConfig { // 定义 AI 配置检查响应结构
  api_key_configured: boolean // 是否配置了 API Key
  api_key_preview?: string | null // 脱敏后的 API Key 预览
  base_url?: string | null // AI Base URL
  model?: string | null // 当前模型名称
  ready: boolean // 是否具备调用 AI 的必要配置
} // AI 配置响应结构结束
