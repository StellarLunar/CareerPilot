import { describe, expect, it, vi } from 'vitest'

import { bossAssistApply, generateJobGreeting } from '../jobs'
import { http } from '../http'

vi.mock('../http', () => ({
  http: {
    post: vi.fn(),
  },
}))

describe('jobs apply assist api', () => {
  it('requests generated greeting for a job', async () => {
    vi.mocked(http.post).mockResolvedValueOnce({
      data: {
        id: 9,
        job_id: 31,
        resume_id: 7,
        greeting_text: '您好，我对这个岗位感兴趣。',
        assist_status: 'generated',
        model: 'test-model',
      },
    })

    const result = await generateJobGreeting(31)

    expect(http.post).toHaveBeenCalledWith('/api/jobs/31/greeting')
    expect(result.assist_status).toBe('generated')
    expect(result.greeting_text).toContain('岗位')
  })

  it('requests semi-auto BOSS assist with an assist id', async () => {
    vi.mocked(http.post).mockResolvedValueOnce({
      data: {
        assist_id: 9,
        job_id: 31,
        assist_status: 'manual_required',
        message: '请复制后手动粘贴。',
      },
    })

    const result = await bossAssistApply(31, { assist_id: 9 })

    expect(http.post).toHaveBeenCalledWith('/api/jobs/31/boss-assist-apply', {
      assist_id: 9,
    }, { timeout: 180000 })
    expect(result.assist_status).toBe('manual_required')
  })
})
