import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../http', () => ({
  http: {
    get: vi.fn(),
    put: vi.fn(),
    post: vi.fn(),
  },
}))

import { http } from '../http'
import { createCrawlTask, getCookieStatus, pauseCrawlTask, saveCookie } from '../crawl'

describe('crawl api', () => {
  beforeEach(() => vi.clearAllMocks())

  it('loads cookie status without exposing cookie content', async () => {
    vi.mocked(http.get).mockResolvedValueOnce({ data: { configured: true, ready: true } })

    await getCookieStatus()

    expect(http.get).toHaveBeenCalledWith('/api/crawl/cookies/status')
  })

  it('validates and saves pasted cookie content', async () => {
    vi.mocked(http.put).mockResolvedValueOnce({ data: { validation_status: 'valid' } })

    await saveCookie('zp_at=secret')

    expect(http.put).toHaveBeenCalledWith('/api/crawl/cookies', { content: 'zp_at=secret' })
  })

  it('creates and controls a crawl task', async () => {
    vi.mocked(http.post)
      .mockResolvedValueOnce({ data: { id: 7, status: 'pending' } })
      .mockResolvedValueOnce({ data: { id: 7, status: 'pausing' } })

    await createCrawlTask({ keyword: 'Python', city: '深圳', limit: 3, risk_acknowledged: true })
    await pauseCrawlTask(7)

    expect(http.post).toHaveBeenNthCalledWith(1, '/api/crawl/tasks', {
      keyword: 'Python', city: '深圳', limit: 3, risk_acknowledged: true,
    })
    expect(http.post).toHaveBeenNthCalledWith(2, '/api/crawl/tasks/7/pause')
  })
})
