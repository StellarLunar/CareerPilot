import { flushPromises, mount } from '@vue/test-utils'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { Resume } from '@/api/types'
import ResumesView from '../ResumesView.vue'
import {
  activateResume,
  createResume,
  deleteResume,
  duplicateResume,
  listResumes,
} from '@/api/resumes'

const { pushMock, promptMock, successMock } = vi.hoisted(() => ({
  pushMock: vi.fn(),
  promptMock: vi.fn(),
  successMock: vi.fn(),
}))

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: pushMock }),
}))

vi.mock('@/api/resumes', () => ({
  activateResume: vi.fn(),
  createResume: vi.fn(),
  deleteResume: vi.fn(),
  duplicateResume: vi.fn(),
  listResumes: vi.fn(),
}))

vi.mock('element-plus', async (importOriginal) => {
  const actual = await importOriginal<typeof import('element-plus')>()
  return {
    ...actual,
    ElMessage: {
      success: successMock,
      error: vi.fn(),
      warning: vi.fn(),
    },
    ElMessageBox: {
      prompt: promptMock,
    },
  }
})

const baseResume: Resume = {
  id: 1,
  name: '默认 Markdown 简历',
  content: '# 张三\n\n## 核心技能\n- Vue',
  content_format: 'markdown',
  status: 'active',
  source: 'manual',
  notes: '主版本',
  resume_type: 'base',
  updated_at: '2026-06-20 10:00:00',
}

const customResume: Resume = {
  id: 2,
  name: '前端开发工程师 · 定制版',
  content: '# 张三\n\n岗位定制内容',
  content_format: 'markdown',
  status: 'inactive',
  source: 'manual',
  notes: '面向 Vue 岗位',
  resume_type: 'job_custom',
  parent_resume_id: 1,
  target_job_id: 9,
  target_job_title: '前端开发工程师',
  target_company: '示例科技',
  updated_at: '2026-06-21 10:00:00',
}

function mockResumeList() {
  vi.mocked(listResumes).mockResolvedValue({
    count: 2,
    items: [customResume, baseResume],
  })
}

async function mountView() {
  const wrapper = mount(ResumesView)
  await flushPromises()
  return wrapper
}

describe('ResumesView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockResumeList()
  })

  it('selects and previews the active resume first', async () => {
    const wrapper = await mountView()

    const cards = wrapper.findAll('[data-test="resume-card"]')
    expect(cards).toHaveLength(2)
    expect(cards[0]?.text()).toContain('默认 Markdown 简历')
    expect(wrapper.get('[data-test="resume-preview"]').text()).toContain('张三')
  })

  it('searches target job metadata and filters by resume type', async () => {
    const wrapper = await mountView()

    await wrapper.get('[data-test="resume-search"]').setValue('示例科技')
    expect(wrapper.findAll('[data-test="resume-card"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('前端开发工程师 · 定制版')

    await wrapper.get('[data-test="resume-search"]').setValue('')
    await wrapper.get('[data-test="filter-base"]').trigger('click')
    expect(wrapper.findAll('[data-test="resume-card"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('默认 Markdown 简历')
  })

  it('creates a base resume and opens the editor', async () => {
    vi.mocked(createResume).mockResolvedValue({ ...baseResume, id: 8, name: '新基础简历' })
    const wrapper = await mountView()

    await wrapper.get('[data-test="new-resume"]').trigger('click')
    await wrapper.get('[data-test="create-name"]').setValue('新基础简历')
    await wrapper.get('[data-test="create-notes"]').setValue('求职主版本')
    await wrapper.get('[data-test="create-content"]').setValue('# 新基础简历')
    await wrapper.get('.create-dialog form').trigger('submit')
    await flushPromises()

    expect(createResume).toHaveBeenCalledWith({
      name: '新基础简历',
      notes: '求职主版本',
      content: '# 新基础简历',
      content_format: 'markdown',
      source: 'manual',
    })
    expect(pushMock).toHaveBeenCalledWith({
      name: 'resume-editor',
      params: { resumeId: '8' },
    })
  })

  it('imports a local markdown file into the create form', async () => {
    const wrapper = await mountView()
    const file = new File(['# 导入的简历'], '候选人简历.md', { type: 'text/markdown' })
    const input = wrapper.get('[data-test="resume-file-input"]')
    Object.defineProperty(input.element, 'files', { value: [file] })

    await input.trigger('change')
    await flushPromises()

    expect((wrapper.get('[data-test="create-name"]').element as HTMLInputElement).value).toBe('候选人简历')
    expect((wrapper.get('[data-test="create-content"]').element as HTMLTextAreaElement).value).toBe('# 导入的简历')
  })

  it('activates a resume and refreshes the application shell', async () => {
    vi.mocked(activateResume).mockResolvedValue({ ...customResume, status: 'active' })
    const shellRefresh = vi.fn()
    window.addEventListener('careerpilot:refresh-shell', shellRefresh)
    const wrapper = await mountView()

    await wrapper.get('[data-test="activate-2"]').trigger('click')
    await flushPromises()

    expect(activateResume).toHaveBeenCalledWith(2)
    expect(listResumes).toHaveBeenCalledTimes(2)
    expect(shellRefresh).toHaveBeenCalledTimes(1)
    window.removeEventListener('careerpilot:refresh-shell', shellRefresh)
  })

  it('duplicates a resume and opens the new version', async () => {
    promptMock.mockResolvedValueOnce({ value: '前端开发工程师 · 定制版 · v2' })
    vi.mocked(duplicateResume).mockResolvedValue({ ...customResume, id: 8, name: '前端开发工程师 · 定制版 · v2' })
    const wrapper = await mountView()

    await wrapper.get('[data-test="duplicate-2"]').trigger('click')
    await flushPromises()

    expect(duplicateResume).toHaveBeenCalledWith(2, {
      name: '前端开发工程师 · 定制版 · v2',
    })
    expect(pushMock).toHaveBeenCalledWith({
      name: 'resume-editor',
      params: { resumeId: '8' },
    })
  })

  it('requires the exact resume name before permanent deletion', async () => {
    promptMock.mockResolvedValueOnce({ value: customResume.name })
    vi.mocked(deleteResume).mockResolvedValue({
      deleted: true,
      resume_id: 2,
      deleted_match_count: 1,
      deleted_assist_count: 2,
    })
    const wrapper = await mountView()

    await wrapper.get('[data-test="delete-2"]').trigger('click')
    await flushPromises()

    expect(deleteResume).toHaveBeenCalledWith(2)
    expect(listResumes).toHaveBeenCalledTimes(2)
    expect(successMock).toHaveBeenCalled()
  })

  it('reserves substantially more space for inline and drawer previews', () => {
    const source = readFileSync(resolve(process.cwd(), 'src/views/ResumesView.vue'), 'utf8')

    expect(source).toContain('clamp(460px, 43cqw, 680px)')
    expect(source).toContain('width: min(900px, 100%)')
  })
})
