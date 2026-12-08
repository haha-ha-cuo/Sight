import { t } from './i18n'
import { preferences } from './preferences'

const stories = [
  ['少数派', '让信息回到它该有的样子', '建立自己的信息节奏。', '10:24', 'https://sspai.com'],
  ['阮一峰的网络日志', '科技爱好者周刊：保持好奇', '工具、想法与开源项目。', '10:18', 'https://www.ruanyifeng.com/blog/weekly/'],
  ['The Verge', 'A quieter, more thoughtful web.', '技术与数字生活的另一种可能。', '10:12', 'https://www.theverge.com'],
  ['少数派', '从桌面开始，整理你的数字生活', '让常用工具各就其位。', '09:56', 'https://sspai.com'],
  ['阮一峰的网络日志', '本周开源：值得一试的小工具', '简单、专注、解决具体问题。', '09:41', 'https://www.ruanyifeng.com/blog/weekly/'],
]

export const demoDigest = {
  demo: true,
  mode: 'feed',
  generated_at: '2026-12-07T02:24:00Z',
  overview: '设计稿中的示例资讯。',
  warnings: [],
  articles: stories.map(([source, title, summary, time, url], index) => ({
    id: 'demo-' + index,
    source, title, summary, url,
    published_at: '2026-12-07T' + time + ':00+08:00',
    summary_kind: 'feed',
  })),
}

export function safeLink(value) {
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : ''
  } catch {
    return ''
  }
}

export function formatTime(value, options = { dateStyle: 'medium', timeStyle: 'short' }) {
  return value ? new Date(value).toLocaleString(preferences.language, options) : t('时间未知')
}

export function downloadDigest(result) {
  const escape = (text) => text.replace(/[\\`*_{}\[\]<>#]/g, '\\$&')
  const content = [
    '# Sight 资讯摘要',
    result.demo ? '> 示例数据，非实时新闻。' : '',
    escape(result.overview),
    ...result.articles.map((article) => {
      const url = safeLink(article.url)
      const original = url ? '\n\n' + (result.demo ? '来源站点' : '原文') + '：<' + url + '>' : ''
      const kind = article.summary_kind === 'ai' ? 'AI 摘要' : '订阅摘要'
      return '## ' + escape(article.title) + '\n\n' + escape(article.summary)
        + '\n\n来源：' + escape(article.source) + ' · ' + kind + original
        + (article.reason ? '\n\n入选理由：' + escape(article.reason) : '')
    }),
    ...result.warnings.map((warning) => '提示：' + escape(warning)),
  ].join('\n\n')
  const url = URL.createObjectURL(new Blob([content], { type: 'text/markdown;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'sight-' + result.generated_at.slice(0, 10) + '.md'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

const REFERENCE_HEADING = '\n\n参考文章：\n'

export function questionWithReferences(question, articles) {
  const references = articles.filter((article) => safeLink(article.url)).map((article) => {
    const title = article.title.replace(/[\[\]\r\n]/g, ' ')
    const summary = article.summary.replace(/\s+/g, ' ').slice(0, 240)
    return '- [' + title + '](<' + safeLink(article.url) + '>) ' + summary
  })
  return question + (references.length ? REFERENCE_HEADING + references.join('\n') : '')
}

export function readQuestion(content) {
  const index = content.lastIndexOf(REFERENCE_HEADING)
  if (index < 0) return { text: content, articles: [] }
  const lines = content.slice(index + REFERENCE_HEADING.length).split('\n')
  const articles = lines.map((line) => {
    const match = /^- \[([^\]]+)\]\(<([^>]+)>\)(?: (.*))?$/.exec(line)
    if (!match || !safeLink(match[2])) return null
    const [, title, url, summary = ''] = match
    return { id: url, title, url, summary, demo: content.slice(0, index).includes('（所附示例资讯仅供演示。）') }
  })
  if (articles.includes(null)) return { text: content, articles: [] }
  return { text: content.slice(0, index), articles }
}
