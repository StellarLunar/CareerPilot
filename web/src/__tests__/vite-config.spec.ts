import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

describe('Vite development server', () => {
  it('binds to the IPv4 loopback address', () => {
    const source = readFileSync(resolve(process.cwd(), 'vite.config.ts'), 'utf8')

    expect(source).toMatch(/server:\s*\{[\s\S]*?host:\s*['"]127\.0\.0\.1['"]/)
  })
})
