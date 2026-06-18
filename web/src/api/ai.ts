import { http } from './http' // 导入统一 axios 实例

import type { AiConfig, ResumeMatch, ResumeMatchListResponse, ResumeSectionPolishRequest, ResumeSectionPolishResult } from './types' // 导入 AI 相关类型

export interface JobAiEvaluation { // 定义岗位 JD AI 评估结果
  id: number // AI 评估记录 ID
  job_id: number // 岗位 ID
  evaluation_type: string // 评估类型
  model: string // 使用的 AI 模型
  score: number // AI 评分
  summary: string // AI 总结
  risks: string[] // 风险点
  suggestions: string[] // 建议
  created_at?: string | null // 创建时间
} // 岗位 JD AI 评估结果结束

export interface JobAiEvaluationListResponse { // 定义岗位 JD AI 评估历史响应
  job_id: number // 岗位 ID
  count: number // 评估历史数量
  items: JobAiEvaluation[] // 评估历史列表
} // 岗位 JD AI 评估历史响应结束

export async function getAiConfig() { // 定义读取 AI 配置状态的函数
  const response = await http.get<AiConfig>('/api/ai/config') // 请求后端 AI 配置检查接口
  return response.data // 返回 AI 配置状态
} // 读取 AI 配置状态函数结束

export async function evaluateJob(jobId: number) { // 定义岗位 JD AI 评估函数
  const response = await http.post<JobAiEvaluation>(`/api/jobs/${jobId}/ai-evaluate`) // 请求后端岗位 JD AI 评估接口
  return response.data // 返回岗位 JD AI 评估结果
} // 岗位 JD AI 评估函数结束

export async function listJobEvaluations(jobId: number) { // 定义读取岗位 JD AI 评估历史的函数
  const response = await http.get<JobAiEvaluationListResponse>(`/api/jobs/${jobId}/ai-evaluations`) // 请求后端岗位 JD AI 评估历史接口
  return response.data // 返回岗位 JD AI 评估历史
} // 读取岗位 JD AI 评估历史函数结束

export async function matchResumeWithJob(jobId: number) { // 定义用当前启用简历匹配岗位的函数
  const response = await http.post<ResumeMatch>(`/api/jobs/${jobId}/resume-match`) // 请求后端简历岗位匹配接口
  return response.data // 返回简历岗位匹配结果
} // 简历岗位匹配函数结束

export async function listResumeMatches(jobId: number) { // 定义读取某个岗位匹配历史的函数
  const response = await http.get<ResumeMatchListResponse>(`/api/jobs/${jobId}/resume-matches`) // 请求后端简历岗位匹配历史接口
  return response.data // 返回简历岗位匹配历史
} // 读取岗位匹配历史函数结束

export async function polishResumeSection(resumeId: number, payload: ResumeSectionPolishRequest) { // 定义简历选中段落润色函数
  const response = await http.post<ResumeSectionPolishResult>(`/api/resumes/${resumeId}/ai-polish-section`, payload) // 请求后端简历段落润色接口
  return response.data // 返回润色预览结果
} // 简历选中段落润色函数结束