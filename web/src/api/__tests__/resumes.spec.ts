import { beforeEach, describe, expect, it, vi } from 'vitest'

import { deleteResume, duplicateResume } from '../resumes'
import { http } from '../http'

vi.mock('../http', () => ({
  http: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}))

describe('resumes api', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('duplicates a resume with the requested version name', async () => {
    vi.mocked(http.post).mockResolvedValueOnce({
      data: { id: 8, name: '前端简历 · v2', status: 'inactive' },
    })

    const result = await duplicateResume(7, { name: '前端简历 · v2' })

    expect(http.post).toHaveBeenCalledWith('/api/resumes/7/duplicate', {
      name: '前端简历 · v2',
    })
    expect(result.id).toBe(8)
  })

  it('permanently deletes a resume', async () => {
    vi.mocked(http.delete).mockResolvedValueOnce({
      data: {
        deleted: true,
        resume_id: 7,
        deleted_match_count: 2,
        deleted_assist_count: 3,
      },
    })

    const result = await deleteResume(7)

    expect(http.delete).toHaveBeenCalledWith('/api/resumes/7')
    expect(result.deleted).toBe(true)
    expect(result.deleted_match_count).toBe(2)
  })
})
