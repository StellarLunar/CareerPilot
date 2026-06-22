export function renderMarkdown(markdown: string) { // 将受支持的 Markdown 安全转换为简历预览 HTML
  const lines = markdown.split(/\r?\n/) // 按行拆分 Markdown 文本
  const html: string[] = [] // 保存 HTML 片段
  let listOpen = false // 记录无序列表是否打开

  for (const rawLine of lines) { // 遍历 Markdown 行
    const line = rawLine.trim() // 清理行首尾空白

    if (!line) { // 空行生成预览间距
      if (listOpen) { html.push('</ul>'); listOpen = false }
      html.push('<div class="preview-gap"></div>')
      continue
    }

    if (line.startsWith('# ')) { // 渲染一级标题
      if (listOpen) { html.push('</ul>'); listOpen = false }
      html.push('<h1>' + renderInlineMarkdown(line.slice(2)) + '</h1>')
      continue
    }

    if (line.startsWith('## ')) { // 渲染二级标题
      if (listOpen) { html.push('</ul>'); listOpen = false }
      html.push('<h2>' + renderInlineMarkdown(line.slice(3)) + '</h2>')
      continue
    }

    if (line.startsWith('**') && line.endsWith('**')) { // 渲染整行强调标题
      if (listOpen) { html.push('</ul>'); listOpen = false }
      html.push('<h3>' + renderInlineMarkdown(line) + '</h3>')
      continue
    }

    if (line.startsWith('- ')) { // 渲染无序列表项
      if (!listOpen) { html.push('<ul>'); listOpen = true }
      html.push('<li>' + renderInlineMarkdown(line.slice(2)) + '</li>')
      continue
    }

    if (listOpen) { html.push('</ul>'); listOpen = false }
    html.push('<p>' + renderInlineMarkdown(line) + '</p>') // 渲染普通段落
  }

  if (listOpen) html.push('</ul>') // 关闭末尾未结束列表
  return html.join('') // 返回完整预览 HTML
}

function renderInlineMarkdown(value: string) { // 渲染受支持的行内强调
  return escapeHtml(value).replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
}

function escapeHtml(value: string) { // 转义嵌入的 HTML，避免 v-html 注入
  return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;')
}
