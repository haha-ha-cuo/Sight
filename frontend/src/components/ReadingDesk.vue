<script setup>
import { computed, nextTick, ref, watch } from 'vue'

import { auth, conversationApi, digestApi, messageApi } from '../api'
import { downloadDigest, formatTime, questionWithReferences, readQuestion, safeLink } from '../reading'
import SightIcon from './SightIcon.vue'
import WorkspaceDialog from './WorkspaceDialog.vue'

const props = defineProps({
  digest: { type: Object, required: true },
  config: { type: Object, default: null },
  configError: { type: String, default: '' },
  agents: { type: Array, required: true },
  sources: { type: Array, required: true },
  active: { type: Boolean, required: true },
})
const emit = defineEmits(['digest', 'conversation', 'login', 'configure', 'history', 'agents'])
const filter = ref('')
const query = ref('')
const configOpen = ref(false)
const sourcePicker = ref(false)
const selected = ref([])
const customUrls = ref('')
const limit = ref(10)
const mode = ref('feed')
const generating = ref(false)
const generationError = ref('')
const agentId = ref('')
const current = ref(null)
const messages = ref([])
const question = ref('')
const attached = ref([])
const relatedOnly = ref(false)
const restored = ref(false)
const sending = ref(false)
const chatError = ref('')
const composer = ref(null)
const chatLog = ref(null)
let conversationVersion = 0

const allSources = computed(() => [...new Map([
  ...(props.config?.sources || []),
  ...props.sources,
].map((source) => [source.url, source])).values()])
const selectedAgent = computed(() => props.agents.find(({ id }) => id === agentId.value))
const aiAvailable = computed(() => selectedAgent.value
  ? props.config?.providers?.[selectedAgent.value.provider] : props.config?.ai_available)
const sources = computed(() => [...new Set(props.digest.articles.map((article) => article.source))])
const displayedMessages = computed(() => messages.value.map((message) => ({
  ...message,
  ...(message.role === 'user' ? readQuestion(message.content) : { text: message.content, articles: [] }),
})))
const relatedArticles = computed(() => [...new Map(
  displayedMessages.value.flatMap(({ articles }) => articles).map((article) => [article.url, article]),
).values()])
const articles = computed(() => {
  const needle = query.value.trim().toLowerCase()
  const list = relatedOnly.value ? relatedArticles.value : props.digest.articles
  return list.filter((article) => (relatedOnly.value || !filter.value || article.source === filter.value)
    && [article.title, article.summary, article.source].some((value) => value?.toLowerCase().includes(needle)))
})
const agentName = computed(() => current.value?.agent_name || selectedAgent.value?.name || '默认 Agent')
const modelName = computed(() => current.value?.model || selectedAgent.value?.model || props.config?.model)

watch(() => props.agents, (agents) => {
  if (!selectedAgent.value) agentId.value = agents[0]?.id || ''
})
watch(allSources, (options) => {
  selected.value = selected.value.filter((url) => options.some((source) => source.url === url))
  if (!selected.value.length && options.length) selected.value = [options[0].url]
}, { immediate: true })
function showNews() {
  filter.value = ''
  query.value = ''
  relatedOnly.value = false
  restored.value = false
}

watch(() => props.digest, showNews)
watch(() => props.active, (active) => {
  if (!active) {
    configOpen.value = false
    sourcePicker.value = false
  }
})
watch(aiAvailable, (available) => {
  if (!available) mode.value = 'feed'
})

function useSources() {
  sourcePicker.value = false
  configOpen.value = true
  if (!props.config) emit('configure')
}

async function generate() {
  if (generating.value) return
  generationError.value = ''
  const urls = [...new Set([...selected.value, ...customUrls.value.split(/\s+/).filter(Boolean)])]
  if (urls.length < 1 || urls.length > (props.config?.max_sources || 5) || urls.some((url) => !safeLink(url))) {
    generationError.value = '请选择或输入 1–5 个有效的 RSS 地址。'
    return
  }
  const userId = auth.user?.id
  generating.value = true
  try {
    const value = await digestApi.generate({
      urls, limit: limit.value, mode: mode.value,
      ...(userId && agentId.value ? { agent_id: agentId.value } : {}),
    })
    if (userId !== auth.user?.id) return
    configOpen.value = false
    emit('digest', value)
  } catch (error) {
    generationError.value = error.message
  } finally {
    generating.value = false
  }
}

function restore(data) {
  conversationVersion += 1
  current.value = data?.conversation || null
  messages.value = data?.messages || []
  attached.value = []
  question.value = ''
  chatError.value = ''
  query.value = ''
  restored.value = Boolean(data)
  relatedOnly.value = restored.value && relatedArticles.value.length > 0
}

function forgetConversation(id) {
  if (id === current.value?.id) restore(null)
}

function startChat() {
  if (sending.value) return
  restore(null)
  composer.value?.focus()
}

function attach(article) {
  if (attached.value.some(({ id }) => id === article.id)) return
  if (attached.value.length >= 5) {
    chatError.value = '每条消息最多关联 5 篇文章。'
    return
  }
  attached.value.push(article)
  composer.value?.focus()
}

function addPrompt(prompt) {
  question.value = prompt
  composer.value?.focus()
}

function onQuestionInput(event) {
  sourcePicker.value = event.target.value.endsWith('@')
}

function pickSource(source) {
  const prefix = question.value.endsWith('@') ? question.value.slice(0, -1).trimEnd() + ' ' : question.value + ' '
  question.value = (prefix.trimStart() + '@' + source.name + '（' + source.url + '） ').slice(0, 6000)
  sourcePicker.value = false
  composer.value?.focus()
}

async function send() {
  if (sending.value || !question.value.trim()) return
  if (!auth.user) {
    emit('login')
    return
  }
  if (!current.value && !selectedAgent.value) {
    chatError.value = '请先创建一个 Agent。'
    return
  }
  const preview = attached.value.some((article) => article.id.startsWith('demo-'))
  const prompt = question.value.trim() + (preview ? '\n（所附示例资讯仅供演示。）' : '')
  const content = questionWithReferences(prompt, attached.value)
  if (content.length > 6000) {
    chatError.value = '问题与关联文章合计最多 6000 字，请缩短问题或移除部分文章。'
    return
  }
  const userId = auth.user.id
  const version = conversationVersion
  sending.value = true
  chatError.value = ''
  sourcePicker.value = false
  try {
    if (!current.value) {
      const data = await conversationApi.create(agentId.value)
      if (userId !== auth.user?.id) return
      emit('conversation', data)
      if (version !== conversationVersion) return
      current.value = data.conversation
    }
    const data = await messageApi.send(current.value.id, content)
    if (userId !== auth.user?.id) return
    emit('conversation', data)
    if (version !== conversationVersion) return
    current.value = data.conversation
    messages.value.push(...data.messages)
    question.value = ''
    attached.value = []
    await nextTick()
    if (chatLog.value) chatLog.value.scrollTop = chatLog.value.scrollHeight
  } catch (error) {
    if (userId === auth.user?.id && version === conversationVersion) chatError.value = error.message
  } finally {
    sending.value = false
  }
}

defineExpose({ restore, forgetConversation, showNews })
</script>

<template>
  <div class="split-layout reading-layout">
    <section class="news-column" aria-labelledby="news-heading" :aria-busy="generating">
      <header class="section-heading">
        <div class="heading-with-count"><h1 id="news-heading">资讯动态</h1><span class="count">{{ digest.articles.length }}</span></div>
        <button v-if="restored" class="text-button accent" type="button" @click="emit('history')">返回历史</button>
        <button v-else class="icon-button" type="button" aria-label="阅读设置" @click="useSources"><SightIcon name="settings" /></button>
      </header>

      <div v-if="restored" class="filter-row">
        <button type="button" :class="{ active: !relatedOnly }" :aria-pressed="!relatedOnly" @click="relatedOnly = false">全部资讯</button>
        <button type="button" :class="{ active: relatedOnly }" :aria-pressed="relatedOnly" @click="relatedOnly = true">本次会话 {{ relatedArticles.length }}</button>
      </div>
      <div v-if="!relatedOnly" class="filter-row" aria-label="筛选来源">
        <button type="button" :class="{ active: !filter }" :aria-pressed="!filter" @click="filter = ''">全部</button>
        <button v-for="source in sources" :key="source" type="button"
          :class="{ active: filter === source }" :aria-pressed="filter === source" @click="filter = source">
          {{ source === '阮一峰的网络日志' ? '阮一峰' : source }}
        </button>
      </div>
      <div v-else class="associated-heading">
        <strong>{{ current?.title }}</strong><small>{{ relatedArticles.length }} 篇关联文章</small>
      </div>

      <label class="search-field">
        <SightIcon name="search" />
        <input v-model="query" type="search" aria-label="在结果中查找" placeholder="在结果中查找" />
      </label>
      <p v-if="generating" class="notice" role="status">正在读取订阅{{ mode === 'ai' ? '并生成摘要' : '' }}…</p>
      <p v-for="warning in digest.warnings" v-show="!relatedOnly" :key="warning" class="notice" role="status">{{ warning }}</p>
      <p v-if="!articles.length && !generating" class="empty-result">
        {{ query ? '没有匹配的资讯。' : relatedOnly ? '本次会话暂无关联文章。' : '本次阅读清单暂无文章。' }}
      </p>
      <article v-for="article in articles" :key="article.id" class="news-story">
        <div class="story-meta">
          <span>{{ article.source || '会话关联文章' }}</span>
          <time v-if="article.published_at" :datetime="article.published_at">{{ formatTime(article.published_at, { hour: '2-digit', minute: '2-digit', ...(digest.demo ? { timeZone: 'Asia/Shanghai' } : {}) }) }}</time>
        </div>
        <h2>
          <a v-if="safeLink(article.url) && (!digest.demo || relatedOnly)" :href="safeLink(article.url)"
            target="_blank" rel="noopener noreferrer">{{ article.title }}</a>
          <template v-else>{{ article.title }}</template>
        </h2>
        <p>{{ article.summary }}</p>
        <div class="story-actions">
          <button class="text-button accent" type="button" :disabled="sending || attached.some(({ id }) => id === article.id)" @click="attach(article)">
            {{ attached.some(({ id }) => id === article.id) ? '已加入对话' : '加入对话' }}
          </button>
          <span v-if="article.summary_kind === 'ai'">AI 摘要</span>
        </div>
      </article>
      <footer v-if="!relatedOnly" class="news-footer">
        <span>{{ digest.demo ? '示例内容 · 非实时新闻' : (digest.mode === 'ai' ? 'AI 中文摘要' : '订阅摘要') + (digest.id ? ' · 已保存' : '') }}</span>
        <button class="text-button" type="button" @click="downloadDigest(digest)">导出 Markdown</button>
      </footer>
    </section>

    <section class="agent-column" aria-labelledby="chat-heading">
      <header class="agent-heading">
        <div class="heading-with-count"><SightIcon name="agent" /><h2 id="chat-heading">{{ agentName }}</h2></div>
        <div class="agent-actions">
          <button v-if="current" class="text-button" type="button" :disabled="sending" @click="startChat">新对话</button>
          <button class="icon-button" type="button" aria-label="管理 Agent" @click="emit('agents')"><SightIcon name="settings" /></button>
        </div>
        <small v-if="modelName">{{ modelName }}</small>
      </header>
      <div v-if="!messages.length" class="prompt-suggestions">
        <h3>从一个问题开始</h3>
        <button v-for="prompt in ['今日要闻', 'AI 与开发工具', '本周开源精选']" :key="prompt" class="prompt-button"
          type="button" :disabled="sending" @click="addPrompt(prompt)">{{ prompt }}<SightIcon name="arrow" /></button>
      </div>
      <div v-else ref="chatLog" class="chat-log" role="log" aria-label="对话消息">
        <article v-for="message in displayedMessages" :key="message.id" class="chat-message" :class="message.role">
          <strong>{{ message.role === 'user' ? '你' : agentName }}</strong>
          <p>{{ message.text }}</p>
          <small v-if="message.articles.length">关联 {{ message.articles.length }} 篇文章</small>
        </article>
      </div>

      <form class="composer" @submit.prevent="send">
        <div v-if="attached.length" class="attachment-list" aria-label="本条消息关联文章">
          <button v-for="article in attached" :key="article.id" :disabled="sending" class="attachment" type="button"
            :aria-label="'移除 ' + article.title" @click="attached = attached.filter(({ id }) => id !== article.id)">
            <span>{{ article.title }}</span><SightIcon name="close" />
          </button>
        </div>
        <textarea ref="composer" v-model="question" rows="3" maxlength="6000" aria-label="向 Agent 提问"
          :placeholder="current ? '继续提问，输入 @ 添加订阅源' : '想了解什么？输入 @ 添加订阅源'"
          :disabled="sending" @input="onQuestionInput" @keydown.esc.stop="sourcePicker = false"
          @keydown.ctrl.enter.prevent="send" @keydown.meta.enter.prevent="send" />
        <div v-if="sourcePicker" class="source-picker">
          <p v-if="!allSources.length" class="muted">暂时没有可用订阅源。</p>
          <button v-for="source in allSources" :key="source.url" type="button" class="text-button" @click="pickSource(source)">
            <SightIcon name="rss" />{{ source.name }}
          </button>
        </div>
        <p v-if="chatError" class="notice error" role="alert">{{ chatError }}</p>
        <p v-if="sending" class="muted" role="status">Agent 正在回复…</p>
        <div class="composer-actions">
          <span class="mode-label"><SightIcon name="chat" />提问</span>
          <button type="button" class="text-button" :disabled="sending" @click="useSources"><SightIcon name="rss" />全部订阅</button>
          <label v-if="!current && agents.length" class="composer-agent">
            <select v-model="agentId" :disabled="sending" aria-label="选择 Agent">
              <option v-for="agent in agents" :key="agent.id" :value="agent.id">{{ agent.name }}</option>
            </select>
          </label>
          <button v-else-if="!auth.user" class="text-button composer-agent" type="button" @click="emit('login')">登录</button>
          <button type="submit" class="send-button" aria-label="发送" :disabled="sending || !question.trim()"><SightIcon name="send" /></button>
        </div>
      </form>
    </section>

    <WorkspaceDialog v-if="configOpen" label="生成阅读清单" @close="configOpen = false">
      <div class="section-heading">
        <h2>生成阅读清单</h2>
        <button class="icon-button" type="button" aria-label="关闭阅读设置" @click="configOpen = false"><SightIcon name="close" /></button>
      </div>
      <p v-if="configError" class="notice error" role="alert">{{ configError }}
        <button class="text-button accent" type="button" @click="emit('configure')">重试</button>
      </p>
      <p v-if="generationError" class="notice error" role="alert">{{ generationError }}</p>
      <form class="stacked-form" @submit.prevent="generate">
        <fieldset :disabled="generating">
          <legend>选择信息源 <small>最多 {{ config?.max_sources || 5 }} 个</small></legend>
          <label v-for="source in allSources" :key="source.url" class="checkbox-row">
            <input v-model="selected" type="checkbox" :value="source.url" />{{ source.name }}
          </label>
        </fieldset>
        <label>自定义 RSS / Atom 地址
          <textarea v-model="customUrls" rows="2" placeholder="每行一个地址" :disabled="generating" />
        </label>
        <label>显示条数
          <select v-model.number="limit" :disabled="generating">
            <option v-for="count in [5, 10, 20]" :key="count" :value="count">{{ count }} 条</option>
          </select>
        </label>
        <label>摘要方式
          <select v-model="mode" :disabled="generating">
            <option value="feed">订阅自带摘要</option>
            <option value="ai" :disabled="!aiAvailable">AI 中文摘要{{ aiAvailable ? '' : ' · 待配置' }}</option>
          </select>
        </label>
        <button class="primary" type="submit" :disabled="generating">{{ generating ? '正在生成…' : '生成阅读清单' }}</button>
      </form>
    </WorkspaceDialog>
  </div>
</template>
