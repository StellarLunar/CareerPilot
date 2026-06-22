import { flushPromises, shallowMount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import AppLayout from '../AppLayout.vue'
import { getActiveResume } from '@/api/resumes'

vi.mock('vue-router', () => ({
  useRoute: () => ({ name: 'resumes', meta: {}, query: {} }),
  useRouter: () => ({ push: vi.fn() }),
}))

vi.mock('@/api/jobs', () => ({
  listJobs: vi.fn().mockResolvedValue({ items: [], count: 0 }),
}))

vi.mock('@/api/ai', () => ({
  getAiConfig: vi.fn().mockResolvedValue({ ready: true }),
}))

vi.mock('@/api/resumes', () => ({
  getActiveResume: vi.fn(),
}))

describe('AppLayout resume shell state', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
    vi.mocked(getActiveResume).mockResolvedValue({ id: 1, name: '默认简历' } as never)
  })

  it('reloads the active resume when the resume library requests a shell refresh', async () => {
    vi.mocked(getActiveResume)
      .mockResolvedValueOnce({ id: 1, name: '旧简历' } as never)
      .mockResolvedValueOnce({ id: 2, name: '新启用简历' } as never)
    const wrapper = shallowMount(AppLayout, {
      global: {
        stubs: {
          RouterLink: { template: '<a><slot /></a>' },
          RouterView: { template: '<main />' },
        },
      },
    })
    await flushPromises()
    expect(wrapper.text()).toContain('旧简历')

    window.dispatchEvent(new CustomEvent('careerpilot:refresh-shell'))
    await flushPromises()

    expect(getActiveResume).toHaveBeenCalledTimes(2)
    expect(wrapper.text()).toContain('新启用简历')
    wrapper.unmount()
  })

  it('fully collapses the sidebar and restores the saved preference', async () => {
    const mountLayout = () => shallowMount(AppLayout, {
      global: {
        stubs: {
          RouterLink: { template: '<a><slot /></a>' },
          RouterView: { template: '<main />' },
        },
      },
    })
    const wrapper = mountLayout()
    await flushPromises()

    await wrapper.get('[data-test="sidebar-toggle"]').trigger('click')

    expect(wrapper.get('.layout-body').classes()).toContain('sidebar-collapsed')
    expect(localStorage.getItem('careerpilot:sidebar-collapsed')).toBe('true')
    expect(wrapper.get('[data-test="sidebar-toggle"]').attributes('aria-label')).toBe('展开菜单')
    wrapper.unmount()

    const restoredWrapper = mountLayout()
    await flushPromises()
    expect(restoredWrapper.get('.layout-body').classes()).toContain('sidebar-collapsed')
    restoredWrapper.unmount()
  })
})
