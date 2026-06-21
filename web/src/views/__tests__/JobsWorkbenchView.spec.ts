import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

const viewPath = resolve(process.cwd(), 'src/views/JobsWorkbenchView.vue')

describe('JobsWorkbenchView apply assist panel', () => {
  it('contains the semi-auto BOSS apply controls', () => {
    const source = readFileSync(viewPath, 'utf-8')

    expect(source).toContain('BOSS 半自动投递')
    expect(source).toContain('data-test="generate-greeting"')
    expect(source).toContain('data-test="boss-assist-apply"')
    expect(source).toContain('data-test="copy-greeting"')
    expect(source).toContain('data-test="mark-applied"')
  })
})
