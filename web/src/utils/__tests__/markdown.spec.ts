import { describe, expect, it } from 'vitest'

import { renderMarkdown } from '../markdown'

describe('renderMarkdown', () => {
  it('renders resume headings, emphasis, lists and paragraphs', () => {
    const html = renderMarkdown(
      '# 张三\n\n## 核心技能\n- **Vue**\n项目经验',
    )

    expect(html).toContain('<h1>张三</h1>')
    expect(html).toContain('<h2>核心技能</h2>')
    expect(html).toContain('<li><strong>Vue</strong></li>')
    expect(html).toContain('<p>项目经验</p>')
  })

  it('escapes embedded html and scripts before rendering', () => {
    const html = renderMarkdown('<script>alert("xss")</script>')

    expect(html).not.toContain('<script>')
    expect(html).toContain('&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;')
  })
})
