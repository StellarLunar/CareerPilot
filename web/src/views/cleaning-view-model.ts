import type { CleaningRecord } from '@/api/cleaning'

export interface CleaningStageInput {
  rangeConfirmed: boolean
  hasPreview: boolean
  hasTask: boolean
  hasAiResult: boolean
  hasRecords: boolean
}

export type CleaningStatusFilter = '全部' | '第一轮已通过' | '第一轮未通过' | 'AI已通过' | 'AI未通过' | '待人工复审'

type RecordLike = Pick<CleaningRecord, 'id' | 'title' | 'company' | 'rule_status' | 'ai_status'> & Partial<CleaningRecord>

export function getCleaningStage(input: CleaningStageInput) {
  if (input.hasAiResult) return 4
  if (input.hasTask && input.hasRecords) return 3
  if (input.rangeConfirmed || input.hasPreview) return 2
  return 1
}

export function filterCleaningRecords<T extends RecordLike>(records: T[], keyword: string, status: CleaningStatusFilter) {
  const term = keyword.trim().toLowerCase()
  return records.filter((record) => {
    const matchedKeyword = !term || [record.title, record.company, record.city, record.salary]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(term))
    const matchedStatus =
      status === '全部' ||
      (status === '第一轮已通过' && record.rule_status === 'passed') ||
      (status === '第一轮未通过' && record.rule_status === 'rejected') ||
      (status === 'AI已通过' && record.ai_status === 'passed') ||
      (status === 'AI未通过' && record.ai_status === 'rejected') ||
      (status === '待人工复审' && ['rejected', 'error', 'ai_failed'].includes(record.rule_status) || status === '待人工复审' && ['rejected', 'error', 'ai_failed'].includes(record.ai_status))
    return matchedKeyword && matchedStatus
  })
}

export function paginateCleaningRecords<T>(records: T[], page: number, pageSize: number) {
  const safePage = Math.max(1, page)
  return records.slice((safePage - 1) * pageSize, safePage * pageSize)
}

export function decideBulkReviewRound(records: Array<Pick<CleaningRecord, 'ai_status'>>) {
  const rounds = new Set(records.map((record) => record.ai_status && record.ai_status !== 'not_started' ? 'ai' : 'rule'))
  if (rounds.size > 1) throw new Error('不能同时批量处理不同复审轮次的岗位')
  return [...rounds][0] as 'rule' | 'ai'
}

export function cleaningReasonText(record: Pick<CleaningRecord, 'failure_reasons'>) {
  return record.failure_reasons.map((reason) => reason.message).filter(Boolean).join('；') || '暂无不通过原因'
}

export function clampPage(page: number, total: number, pageSize: number) {
  return Math.min(Math.max(1, page), Math.max(1, Math.ceil(total / pageSize)))
}
