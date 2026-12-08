import { t } from './i18n'

export function activityEntries(conversations, digests, articles = []) {
  return [
    ...conversations.map((chat) => ({
      id: chat.id,
      type: 'conversation',
      title: chat.title,
      detail: chat.agent_name,
      time: chat.updated_at,
    })),
    ...digests.map((digest) => ({
      id: digest.id,
      type: 'digest',
      title: digest.overview,
      detail: (digest.demo ? t('示例清单') + ' · ' : '') + t('{count} 篇文章', { count: digest.count }),
      time: digest.created_at,
    })),
    ...articles.map((article) => ({
      ...article,
      type: 'article',
      detail: article.source + ' · ' + t('已读'),
      time: article.read_at,
    })),
  ].sort((left, right) => Date.parse(right.time) - Date.parse(left.time))
}

export function localDateKey(value) {
  return new Date(value).toLocaleDateString('sv-SE')
}
