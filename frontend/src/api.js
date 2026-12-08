import { reactive } from 'vue'

export const auth = reactive({ user: null, csrfToken: '', ready: false })

async function api(path, options = {}) {
  let response
  const requestUserId = auth.user?.id
  try {
    response = await fetch(path, {
      ...options,
      credentials: 'same-origin',
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(auth.csrfToken ? { 'X-CSRF-Token': auth.csrfToken } : {}),
        ...options.headers,
      },
      body: options.body ? JSON.stringify(options.body) : undefined,
      signal: options.signal ?? AbortSignal.timeout(15000),
    })
  } catch (error) {
    throw new Error(error.name === 'TimeoutError' ? '请求超时，请稍后重试。' : '无法连接后端，请确认服务已启动。')
  }
  const data = response.status === 204 ? {} : await response.json().catch(() => null)
  if (response.status === 401 && requestUserId === auth.user?.id) auth.user = null
  if (!response.ok || !data) {
    const error = new Error(data?.message || '后端未返回有效响应，请稍后重试。')
    error.status = response.status
    throw error
  }
  if ('csrf_token' in data) auth.csrfToken = data.csrf_token
  if ('user' in data) auth.user = data.user
  return data
}

export async function initAuth() {
  try {
    await api('/api/user/me')
  } finally {
    auth.ready = true
  }
}

export const userApi = {
  authenticate: (action, body) => api('/api/user/' + action, { method: 'POST', body }),
  logout: () => api('/api/user/logout', { method: 'POST' }),
}

export const digestApi = {
  config: () => api('/api/digest/config'),
  list: () => api('/api/digest'),
  get: (id) => api('/api/digest/' + id),
  remove: (id) => api('/api/digest/' + id, { method: 'DELETE' }),
  generate: (body) => api('/api/digest', { method: 'POST', body, signal: AbortSignal.timeout(180000) }),
}

export const agentApi = {
  list: () => api('/api/agent'),
  save: (body, id) => api(id ? '/api/agent/' + id : '/api/agent', { method: id ? 'PUT' : 'POST', body }),
  remove: (id) => api('/api/agent/' + id, { method: 'DELETE' }),
}

export const sourceApi = {
  list: () => api('/api/source'),
  save: (body, id) => api(id ? '/api/source/' + id : '/api/source', { method: id ? 'PUT' : 'POST', body }),
  remove: (id) => api('/api/source/' + id, { method: 'DELETE' }),
}

export const readingApi = {
  list: () => api('/api/reading'),
  record: (body) => api('/api/reading', { method: 'POST', body }),
  remove: (id) => api('/api/reading/' + id, { method: 'DELETE' }),
}

export const conversationApi = {
  list: () => api('/api/conversation'),
  get: (id) => api('/api/conversation/' + id),
  create: (agentId) => api('/api/conversation', { method: 'POST', body: { agent_id: agentId } }),
  remove: (id) => api('/api/conversation/' + id, { method: 'DELETE' }),
}

export const messageApi = {
  send: (conversationId, content) => api('/api/message', {
    method: 'POST',
    body: { conversation_id: conversationId, content },
    signal: AbortSignal.timeout(120000),
  }),
}
