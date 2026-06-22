import { describe, it, expect } from 'vitest'

import { shallowMount } from '@vue/test-utils'
import App from '../App.vue'

describe('App', () => {
  it('renders the application layout', () => {
    const wrapper = shallowMount(App, {
      global: {
        stubs: {
          AppLayout: { template: '<div data-test="app-layout" />' },
        },
      },
    })

    expect(wrapper.find('[data-test="app-layout"]').exists()).toBe(true)
  })
})
