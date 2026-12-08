import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'

import { safeLink } from './reading'

const markdown = new MarkdownIt({ html: false, linkify: true, breaks: true })
markdown.validateLink = (url) => Boolean(safeLink(url))
markdown.renderer.rules.link_open = (tokens, index, options, env, renderer) => {
  tokens[index].attrSet('target', '_blank')
  tokens[index].attrSet('rel', 'noopener noreferrer')
  return renderer.renderToken(tokens, index, options)
}
// 回复中的图片仅显示描述，避免自动加载模型提供的外部资源。
markdown.renderer.rules.image = (tokens, index) => markdown.utils.escapeHtml(tokens[index].content)

export function articleLinks(content) {
  const articles = new Map()
  for (const block of markdown.parse(content, {})) {
    if (block.type !== 'inline') continue
    let link = null
    for (const token of block.children) {
      if (token.type === 'link_open') {
        const url = safeLink(token.attrGet('href'))
        link = url ? { id: url, url, title: '', summary: '', source: new URL(url).hostname } : null
      } else if (token.type === 'link_close' && link) {
        link.title = link.title.trim() || link.url
        articles.set(link.url, link)
        link = null
      } else if (link && ['text', 'code_inline', 'image'].includes(token.type)) {
        link.title += token.content
      }
    }
  }
  return [...articles.values()]
}

export function renderMarkdown(content) {
  return DOMPurify.sanitize(markdown.render(content), {
    ALLOWED_TAGS: [
      'p', 'br', 'strong', 'em', 's', 'a', 'blockquote', 'ul', 'ol', 'li',
      'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'code', 'hr',
      'table', 'thead', 'tbody', 'tr', 'th', 'td',
    ],
    ALLOWED_ATTR: ['href', 'title', 'target', 'rel', 'class', 'start'],
    ALLOW_DATA_ATTR: false,
    ALLOW_ARIA_ATTR: false,
  })
}
