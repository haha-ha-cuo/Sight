export function activityEntries(conversations, digests) {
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
      detail: (digest.demo ? '示例清单 · ' : '') + digest.count + ' 篇文章',
      time: digest.created_at,
    })),
  ].sort((left, right) => Date.parse(right.time) - Date.parse(left.time))
}

export function localDateKey(value) {
  return new Date(value).toLocaleDateString('sv-SE')
}
