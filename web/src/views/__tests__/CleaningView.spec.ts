import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import {
  decideBulkReviewRound,
  filterCleaningRecords,
  getCleaningStage,
  paginateCleaningRecords,
} from '../cleaning-view-model'

const viewSource = readFileSync(resolve(process.cwd(), 'src/views/CleaningView.vue'), 'utf-8')
const aiPanelSource = readFileSync(resolve(process.cwd(), 'src/components/cleaning/AiCleaningPanel.vue'), 'utf-8')

const records = [
  { id: 1, title: 'Java开发工程师', company: '星海科技', rule_status: 'passed', ai_status: 'not_started' },
  { id: 2, title: '电商运营', company: '云帆贸易', rule_status: 'rejected', ai_status: 'rejected' },
  { id: 3, title: '后端开发', company: '远望网络', rule_status: 'passed', ai_status: 'passed' },
]

describe('清洗中心页面模型', () => {
  it('根据清洗进度确定当前阶段', () => {
    expect(getCleaningStage({ rangeConfirmed: false, hasPreview: false, hasTask: false, hasAiResult: false, hasRecords: false })).toBe(1)
    expect(getCleaningStage({ rangeConfirmed: true, hasPreview: true, hasTask: false, hasAiResult: false, hasRecords: false })).toBe(2)
    expect(getCleaningStage({ rangeConfirmed: true, hasPreview: true, hasTask: true, hasAiResult: false, hasRecords: true })).toBe(3)
    expect(getCleaningStage({ rangeConfirmed: true, hasPreview: true, hasTask: true, hasAiResult: true, hasRecords: true })).toBe(4)
  })

  it('支持按关键词和中文状态筛选结果', () => {
    expect(filterCleaningRecords(records, '星海', '全部')).toHaveLength(1)
    expect(filterCleaningRecords(records, '', '第一轮未通过').map((item) => item.id)).toEqual([2])
    expect(filterCleaningRecords(records, '', 'AI已通过').map((item) => item.id)).toEqual([3])
  })

  it('每页固定显示十条记录', () => {
    const manyRecords = Array.from({ length: 23 }, (_, index) => ({ ...records[0], id: index + 1 }))
    expect(paginateCleaningRecords(manyRecords, 2, 10)).toHaveLength(10)
    expect(paginateCleaningRecords(manyRecords, 3, 10)).toHaveLength(3)
  })

  it('批量复审禁止混合第一轮与第二轮记录', () => {
    expect(decideBulkReviewRound([records[0]!])).toBe('rule')
    expect(decideBulkReviewRound([records[1]!, records[2]!])).toBe('ai')
    expect(() => decideBulkReviewRound([records[0]!, records[2]!])).toThrow('不能同时批量处理不同复审轮次的岗位')
  })
})

describe('清洗中心完整页面', () => {
  it('包含完整的七个业务区域', () => {
    for (const text of ['岗位数据治理', '本次清洗任务', '选择清洗范围', '第一轮规则清洗', '实时预览', '第二轮 AI 复筛', '清洗结果与人工复审']) {
      expect(viewSource).toContain(text)
    }
  })

  it('保留三种范围和必要规则', () => {
    for (const text of ['指定抓取批次', '全部未清洗', '以前未通过', '学历要求', '工作经验', '公司人数']) {
      expect(viewSource).toContain(text)
    }
    expect(viewSource).not.toContain('failure_action')
  })

  it('所有面向用户的清洗状态均使用中文', () => {
    for (const text of ['第一轮状态', '第二轮状态', '不通过原因', '人工复审', '批量通过', '批量不通过']) {
      expect(viewSource).toContain(text)
    }
  })

  it('AI启动确认使用产品化弹窗并提供预估和执行加载态', () => {
    for (const text of ['即将启动第二轮 AI 复筛', '预计处理岗位', '预估费用']) {
      expect(viewSource).toContain(text)
    }
    for (const text of ['AI 正在复筛岗位，请不要重复提交', '正在预估费用…', '正在启动 AI…']) {
      expect(aiPanelSource).toContain(text)
    }
    expect(viewSource).toContain('ai-confirm-dialog')
    expect(viewSource).not.toContain('ElMessageBox.confirm')
  })
})
