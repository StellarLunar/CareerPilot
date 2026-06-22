import { http } from './http' // 导入统一 axios 实例

import type { ApiListResponse, DeleteResumeResult, DuplicateResumePayload, Resume, ResumePayload } from './types' // 导入简历相关类型

export interface ListResumesParams { // 定义简历列表查询参数
  status?: string // 可选简历状态，例如 active 或 inactive
} // 简历列表查询参数结束

export async function listResumes(params: ListResumesParams = {}) { // 定义读取简历列表的函数
  const response = await http.get<ApiListResponse<Resume>>('/api/resumes', { params }) // 请求后端简历列表接口
  return response.data // 返回后端响应数据
} // 读取简历列表函数结束

export async function createResume(payload: ResumePayload) { // 定义创建简历的函数
  const response = await http.post<Resume>('/api/resumes', payload) // 请求后端创建简历接口
  return response.data // 返回创建后的简历数据
} // 创建简历函数结束

export async function getResume(resumeId: number) { // 定义读取单份简历详情的函数
  const response = await http.get<Resume>(`/api/resumes/${resumeId}`) // 请求后端简历详情接口
  return response.data // 返回简历详情数据
} // 读取简历详情函数结束

export async function updateResume(resumeId: number, payload: Partial<ResumePayload>) { // 定义更新简历的函数
  const response = await http.post<Resume>(`/api/resumes/${resumeId}`, payload) // 请求后端更新简历接口
  return response.data // 返回更新后的简历数据
} // 更新简历函数结束

export async function activateResume(resumeId: number) { // 定义启用简历的函数
  const response = await http.post<Resume>(`/api/resumes/${resumeId}/activate`) // 请求后端启用简历接口
  return response.data // 返回启用后的简历数据
} // 启用简历函数结束

export async function getActiveResume() { // 定义读取当前启用简历的函数
  const response = await http.get<Resume>('/api/resumes/active/current') // 请求后端当前启用简历接口
  return response.data // 返回当前启用简历数据
} // 读取当前启用简历函数结束

export async function customizeResumeFromJob(jobId: number) { // 定义从岗位复制一份定制简历的函数
  const response = await http.post<Resume>(`/api/resumes/customize-from-job/${jobId}`) // 请求后端岗位定制简历创建接口
  return response.data // 返回刚创建的定制简历数据
} // 从岗位复制定制简历函数结束

export async function duplicateResume(resumeId: number, payload: DuplicateResumePayload) { // 定义复制简历版本函数
  const response = await http.post<Resume>(`/api/resumes/${resumeId}/duplicate`, payload) // 请求后端复制简历接口
  return response.data // 返回新版本简历
} // 复制简历版本函数结束

export async function deleteResume(resumeId: number) { // 定义永久删除简历函数
  const response = await http.delete<DeleteResumeResult>(`/api/resumes/${resumeId}`) // 请求后端删除简历接口
  return response.data // 返回删除数量摘要
} // 永久删除简历函数结束
