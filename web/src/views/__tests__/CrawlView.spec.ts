import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

const source = readFileSync(resolve(process.cwd(), 'src/views/CrawlView.vue'), 'utf-8')

describe('数据抓取页面', () => {
  it('强制选择职业类型并展示批次信息', () => {
    expect(source).toContain('职业类型')
    expect(source).toContain('请先选择职业类型')
    expect(source).toContain('批次名称')
    expect(source).toContain('career_type_id')
  })

  it('所有可见任务状态通过中文标签展示', () => {
    expect(source).toContain('status_label')
    expect(source).toContain('开始抓取')
    expect(source).toContain('实时日志')
    expect(source).toContain('本次抓取结果')
  })
})
