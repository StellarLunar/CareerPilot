import { http } from './http'

export type CrawlTaskStatus = 'pending' | 'running' | 'pausing' | 'paused' | 'stopping' | 'stopped' | 'succeeded' | 'failed'

export interface CookieStatus {
  configured: boolean
  ready: boolean
  storage_source: 'database' | 'file' | null
  cookie_count?: number
  validation_status?: 'valid' | 'invalid' | 'indeterminate'
  login_confirmed_at?: string | null
  message: string
}

export interface CookieHistoryRecord {
  id: number | null
  cookie_fingerprint?: string
  cookie_count?: number
  input_format?: string
  validation_status: string
  validation_message?: string
  submitted_at?: string
  login_confirmed_at?: string | null
  last_validated_at?: string
  validation_count?: number
  is_active: boolean
  storage_source: string
}

export interface CrawlTaskPayload {
  career_type_id: number
  keyword: string
  city: string
  limit: number
  risk_acknowledged: boolean
}

export interface CrawlTask {
  id: number
  career_type_id: number
  career_type_name: string
  batch_name: string
  source?: string
  keyword: string
  city: string
  city_code?: string | null
  limit: number
  status: CrawlTaskStatus
  status_label: string
  processed_count: number
  inserted_count: number
  duplicate_count: number
  skipped_count: number
  current_job_title?: string | null
  error_message?: string | null
  created_at: string
  started_at?: string | null
  finished_at?: string | null
}

export interface CrawlTaskLog {
  id: number
  task_id: number
  level: 'info' | 'warning' | 'error'
  event: string
  message: string
  created_at: string
}

export interface CrawlResult {
  id: number
  task_id: number
  job_id?: number | null
  title?: string
  company?: string
  salary?: string
  city?: string
  outcome: 'inserted' | 'duplicate' | 'skipped'
  outcome_label: string
  message?: string | null
  created_at: string
}

interface ListResponse<T> { items: T[]; count: number }

export async function getCookieStatus() {
  return (await http.get<CookieStatus>('/api/crawl/cookies/status')).data
}

export async function listCookieHistory(limit = 20) {
  return (await http.get<ListResponse<CookieHistoryRecord>>('/api/crawl/cookies/history', { params: { limit } })).data
}

export async function saveCookie(content: string) {
  return (await http.put<CookieHistoryRecord>('/api/crawl/cookies', { content })).data
}

export async function validateCurrentCookie() {
  return (await http.post<CookieHistoryRecord>('/api/crawl/cookies/validate')).data
}

export async function createCrawlTask(payload: CrawlTaskPayload) {
  return (await http.post<CrawlTask>('/api/crawl/tasks', payload)).data
}

export async function listCrawlTasks(limit = 10) {
  return (await http.get<ListResponse<CrawlTask>>('/api/crawl/tasks', { params: { limit } })).data
}

export async function getCrawlTask(taskId: number) {
  return (await http.get<CrawlTask>(`/api/crawl/tasks/${taskId}`)).data
}

export async function listCrawlTaskLogs(taskId: number, afterId = 0) {
  return (await http.get<ListResponse<CrawlTaskLog>>(`/api/crawl/tasks/${taskId}/logs`, { params: { after_id: afterId } })).data
}

export async function listCrawlTaskResults(taskId: number, afterId = 0) {
  return (await http.get<ListResponse<CrawlResult>>(`/api/crawl/tasks/${taskId}/results`, { params: { after_id: afterId } })).data
}

export async function pauseCrawlTask(taskId: number) {
  return (await http.post<CrawlTask>(`/api/crawl/tasks/${taskId}/pause`)).data
}

export async function resumeCrawlTask(taskId: number) {
  return (await http.post<CrawlTask>(`/api/crawl/tasks/${taskId}/resume`)).data
}

export async function stopCrawlTask(taskId: number) {
  return (await http.post<CrawlTask>(`/api/crawl/tasks/${taskId}/stop`)).data
}
