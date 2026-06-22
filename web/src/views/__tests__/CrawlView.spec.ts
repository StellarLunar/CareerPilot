import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

const source = readFileSync(resolve(process.cwd(), 'src/views/CrawlView.vue'), 'utf-8')

describe('CrawlView console', () => {
  it('contains cookie management without rendering stored cookie values', () => {
    expect(source).toContain('Cookie 管理')
    expect(source).toContain('验证并保存')
    expect(source).toContain('重新验证')
    expect(source).toContain('listCookieHistory')
    expect(source).not.toContain('cookie_json')
  })

  it('contains task controls, live logs, statistics and results', () => {
    expect(source).toContain('开始抓取')
    expect(source).toContain('暂停')
    expect(source).toContain('继续')
    expect(source).toContain('停止')
    expect(source).toContain('实时日志')
    expect(source).toContain('本次抓取结果')
    expect(source).toContain('listCrawlTaskResults')
  })
})
