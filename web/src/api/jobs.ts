import { http } from './http' // 导入统一 axios 实例

import type { ApiListResponse, BossAssistApplyPayload, BossAssistApplyResult, Job, JobApplyAssist } from './types' // 导入岗位相关类型

export interface ListJobsParams { // 定义岗位列表查询参数
  status?: string // 可选过滤状态，对应后端 filter_status
  limit?: number // 可选返回数量限制
} // 岗位列表查询参数结束

export interface ReviewStatusPayload { // 定义人工筛选状态提交数据
  status: string // 人工筛选状态，例如 pending、liked、ignored
} // 人工筛选状态提交数据结束

export interface ApplicationStatusPayload { // 定义投递状态提交数据
  status: string // 投递状态，例如 not_applied、applied、interviewing、rejected、offered
  notes?: string | null // 可选备注
} // 投递状态提交数据结束

export async function listJobs(params: ListJobsParams = {}) { // 定义读取岗位列表的函数
  const response = await http.get<ApiListResponse<Job>>('/api/jobs', { params }) // 请求后端岗位列表接口
  return response.data // 返回后端响应数据
} // 读取岗位列表函数结束

export async function getJob(jobId: number) { // 定义读取单个岗位详情的函数
  const response = await http.get<Job>(`/api/jobs/${jobId}`) // 请求后端岗位详情接口
  return response.data // 返回岗位详情数据
} // 读取岗位详情函数结束

export async function updateReviewStatus(jobId: number, payload: ReviewStatusPayload) { // 定义更新人工筛选状态的函数
  const response = await http.post<Job>(`/api/jobs/${jobId}/review-status`, payload) // 请求后端人工筛选状态接口
  return response.data // 返回更新后的岗位数据
} // 更新人工筛选状态函数结束

export async function updateApplicationStatus(jobId: number, payload: ApplicationStatusPayload) { // 定义更新投递状态的函数
  const response = await http.post<Job>(`/api/jobs/${jobId}/application-status`, payload) // 请求后端投递状态接口
  return response.data // 返回更新后的岗位数据
} // 更新投递状态函数结束

export async function generateJobGreeting(jobId: number) { // 定义生成 BOSS 打招呼语的函数
  const response = await http.post<JobApplyAssist>(`/api/jobs/${jobId}/greeting`) // 请求后端生成打招呼语接口
  return response.data // 返回新建的辅助投递记录
} // 生成 BOSS 打招呼语函数结束

export async function bossAssistApply(jobId: number, payload: BossAssistApplyPayload) { // 定义启动 BOSS 半自动投递辅助的函数
  const response = await http.post<BossAssistApplyResult>(`/api/jobs/${jobId}/boss-assist-apply`, payload, { timeout: 180000 }) // 请求后端半自动投递辅助接口，浏览器自动化允许更长等待
  return response.data // 返回辅助执行结果
} // 启动 BOSS 半自动投递辅助函数结束
