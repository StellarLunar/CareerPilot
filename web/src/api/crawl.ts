export interface CrawlTaskPayload { // 定义创建抓取任务时需要的配置
  source: 'boss' // 数据源，当前只支持 boss
  keyword: string // 搜索关键词
  city: string // 搜索城市
  page_limit: number // 页数上限
  interval_range: string // 抓取间隔范围，例如 8-15
  risk_mode: 'conservative' | 'normal' // 风控模式
  new_only: boolean // 是否只抓新岗位
  fetch_detail: boolean // 是否抓详情页
} // 抓取任务配置结束

export interface CrawlTask { // 定义抓取任务状态
  id: string // 前端临时任务 ID，后端接入后会换成真实 ID
  status: 'idle' | 'running' | 'paused' | 'stopped' | 'finished' | 'failed' // 任务状态
  progress: number // 任务进度，范围 0 到 100
  crawled_count: number // 已抓取数量
  new_count: number // 新增数量
  duplicate_count: number // 重复数量
  filtered_count: number // 过滤数量
  current_page: number // 当前页码
  total_pages: number // 总页数
  current_job_title: string // 当前处理的岗位名称
} // 抓取任务状态结束

export interface CrawlTaskLog { // 定义抓取任务日志
  id: string // 日志 ID
  level: 'info' | 'warning' | 'error' // 日志级别
  message: string // 日志内容
  created_at: string // 日志时间
} // 抓取任务日志结束

export interface CrawlResultPreview { // 定义抓取结果预览
  id: string // 前端临时结果 ID
  title: string // 岗位名称
  company: string // 公司名称
  salary: string // 薪资
  city: string // 城市
  status: '新增' | '重复' | '过滤' // 抓取结果状态
  created_at: string // 创建时间
} // 抓取结果预览结束

export function createLocalCrawlTask(payload: CrawlTaskPayload): CrawlTask { // 创建一个前端本地模拟抓取任务
  return { // 返回本地模拟任务对象
    id: `local-${Date.now()}`, // 使用当前时间生成本地临时任务 ID
    status: 'idle', // 默认任务状态是未开始
    progress: 0, // 默认进度是 0
    crawled_count: 0, // 默认已抓取数量是 0
    new_count: 0, // 默认新增数量是 0
    duplicate_count: 0, // 默认重复数量是 0
    filtered_count: 0, // 默认过滤数量是 0
    current_page: 0, // 默认当前页是 0
    total_pages: payload.page_limit, // 总页数来自任务配置
    current_job_title: '未开始', // 默认当前岗位是未开始
  } // 本地模拟任务对象结束
} // 创建本地模拟抓取任务函数结束