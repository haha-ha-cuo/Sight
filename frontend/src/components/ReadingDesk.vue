<script setup>
import { computed, nextTick, ref, watch } from 'vue'

import { t } from '../i18n'
import { auth, conversationApi, digestApi, messageApi } from '../api'
import { articleLinks } from '../markdown'
import { downloadDigest, formatTime, questionWithReferences, readQuestion, safeLink } from '../reading'
import MarkdownContent from './MarkdownContent.vue'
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
const emit = defineEmits(['digest', 'conversation', 'login', 'configure', 'history', 'agents', 'read'])
const filter = ref('agent')
const query = ref('')
const configOpen = ref(false)
const sourcePicker = ref(false)
const selected = ref([])
const customUrls = ref('')
const limit = ref(10)
const mode = ref('feed')
const requirement = ref('')
const generating = ref(false)
const generationError = ref('')
const agentId = ref('')
const current = ref(null)
const messages = ref([])
const question = ref('')
const attached = ref([])
const relatedOnly = computed(() => filter.value === 'agent')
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
const displayedMessages = computed(() => messages.value.map((message) => ({
  ...message,
  ...(message.role === 'user' ? readQuestion(message.content) : { text: message.content, articles: articleLinks(message.content) }),
})))
const digestArticles = computed(() => props.digest.articles.map((article) => ({ ...article, demo: props.digest.demo })))
const relatedArticles = computed(() => {
  const known = new Map(digestArticles.value.map((article) => [article.url, article]))
  return [...new Map(displayedMessages.value.flatMap(({ articles }) => articles).map((article) => [
    article.url, known.get(article.url) || article,
  ])).values()]
})
const agentArticles = computed(() => current.value ? relatedArticles.value : props.digest.demo ? [] : digestArticles.value)
const allArticles = computed(() => [...new Map([
  ...digestArticles.value, ...relatedArticles.value,
].map((article) => [article.url, article])).values()])
const activeSource = computed(() => props.sources.find((source) => 'source:' + source.id === filter.value))
const articles = computed(() => {
  const needle = query.value.trim().toLowerCase()
  const list = relatedOnly.value ? agentArticles.value : allArticles.value
  return list.filter((article) => (!activeSource.value || safeLink(article.source_url) === safeLink(activeSource.value.url))
    && [article.title, article.summary, article.source].some((value) => value?.toLowerCase().includes(needle)))
})
const agentName = computed(() => current.value?.agent_name || selectedAgent.value?.name || t('默认 Agent'))
const modelName = computed(() => current.value?.model || selectedAgent.value?.model || props.config?.model)

watch(() => props.agents, (agents) => {
  if (!selectedAgent.value) agentId.value = agents[0]?.id || ''
})
watch(allSources, (options) => {
  selected.value = selected.value.filter((url) => options.some((source) => source.url === url))
  if (!selected.value.length && options.length) selected.value = [options[0].url]
}, { immediate: true })
function showNews() {
  filter.value = 'all'
  query.value = ''
  restored.value = false
}

function openArticle(article) {
  if (article.demo) return
  emit('read', article)
}

watch(() => props.digest, showNews)
watch(() => props.sources, () => {
  if (filter.value.startsWith('source:') && !activeSource.value) filter.value = 'all'
})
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
      requirement: mode.value === 'ai' ? requirement.value.trim() : '',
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
  filter.value = 'agent'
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
        <div class="heading-with-count"><h1 id="news-heading">{{ t('资讯动态') }}</h1><span class="count">{{ articles.length }}</span></div>
        <button v-if="restored" class="text-button accent" type="button" @click="emit('history')">{{ t('返回历史') }}</button>
        <button v-else class="icon-button" type="button" :aria-label="t('阅读设置')" @click="useSources"><SightIcon name="settings" /></button>
      </header>

      <div class="filter-row" :aria-label="t('筛选文章清单')">
        <button type="button" :class="{ active: relatedOnly }" :aria-pressed="relatedOnly" @click="filter = 'agent'">Agent</button>
        <button type="button" :class="{ active: filter === 'all' }" :aria-pressed="filter === 'all'" @click="filter = 'all'">{{ t('全部') }}</button>
        <button v-for="source in props.sources" :key="source.id" type="button"
          :class="{ active: filter === 'source:' + source.id }" :aria-pressed="filter === 'source:' + source.id" @click="filter = 'source:' + source.id">
          {{ source.name }}
        </button>
      </div>
      <div v-if="relatedOnly && current" class="associated-heading">
        <strong>{{ current?.title }}</strong><small>{{ t('{count} 篇关联文章', { count: relatedArticles.length }) }}</small>
      </div>

      <label class="search-field">
        <SightIcon name="search" />
        <input v-model="query" type="search" :aria-label="t('在结果中查找')" :placeholder="t('在结果中查找')" />
      </label>
      <p v-if="generating" class="notice" role="status">{{ t(mode === 'ai' ? '正在读取订阅并生成摘要…' : '正在读取订阅…') }}</p>
      <p v-if="digest.task && digest.overview && !activeSource && (!relatedOnly || !current)" class="notice">{{ digest.overview }}</p>
      <p v-for="warning in digest.warnings" v-show="!relatedOnly" :key="warning" class="notice" role="status">{{ warning }}</p>
      <p v-if="!articles.length && !generating" class="empty-result">
        {{ query ? t('没有匹配的资讯。') : activeSource ? t('当前结果中没有来自该订阅的文章，可在阅读设置中选择该订阅生成清单。') : relatedOnly ? t('Agent 尚未列出文章。可以生成阅读清单，或在对话中让 Agent 列出文章链接。') : t('本次阅读清单暂无文章。') }}
      </p>
      <article v-for="article in articles" :key="article.id" class="news-story">
        <div class="story-content">
          <div class="story-meta">
            <span>{{ article.source || t('会话关联文章') }}</span>
            <time v-if="article.published_at" :datetime="article.published_at">{{ formatTime(article.published_at, { hour: '2-digit', minute: '2-digit', ...(article.demo ? { timeZone: 'Asia/Shanghai' } : {}) }) }}</time>
          </div>
          <h2>
            <a v-if="safeLink(article.url)" :href="safeLink(article.url)"
              target="_blank" rel="noopener noreferrer" @click="openArticle(article)" @auxclick.middle="openArticle(article)">{{ article.title }}</a>
            <template v-else>{{ article.title }}</template>
          </h2>
          <p>{{ article.summary }}</p>
          <p v-if="article.reason" class="muted">{{ t('入选理由') }}：{{ article.reason }}</p>
          <div class="story-actions">
            <button class="text-button accent" type="button" :disabled="sending || attached.some(({ id }) => id === article.id)" @click="attach(article)">
              {{ attached.some(({ id }) => id === article.id) ? t('已加入对话') : t('加入对话') }}
            </button>
            <span v-if="article.summary_kind === 'ai'">{{ t('AI 摘要') }}</span>
          </div>
        </div>
        <a v-if="safeLink(article.url)" class="icon-button article-link" :href="safeLink(article.url)"
          :aria-label="t(article.demo ? '访问来源站点：{title}' : '阅读原文：{title}', { title: article.title })"
          :title="article.demo ? t('访问来源站点（示例内容）') : t('阅读原文')"
          target="_blank" rel="noopener noreferrer" @click="openArticle(article)" @auxclick.middle="openArticle(article)">
          <SightIcon name="external" />
        </a>
      </article>
      <footer v-if="!relatedOnly" class="news-footer">
        <span>{{ digest.demo ? t('示例内容 · 非实时新闻') : (digest.mode === 'ai' ? t('AI 中文摘要') : t('订阅摘要')) + (digest.id ? ' · ' + t('已保存') : '') }}</span>
        <button class="text-button" type="button" @click="downloadDigest(digest)">{{ t('导出 Markdown') }}</button>
      </footer>
    </section>

    <section class="agent-column" aria-labelledby="chat-heading">
      <header class="agent-heading">
        <div class="heading-with-count"><SightIcon name="agent" /><h2 id="chat-heading">{{ agentName }}</h2></div>
        <div class="agent-actions">
          <button v-if="current" class="text-button" type="button" :disabled="sending" @click="startChat">{{ t('新对话') }}</button>
          <button class="icon-button" type="button" :aria-label="t('管理 Agent')" @click="emit('agents')"><SightIcon name="settings" /></button>
        </div>
        <small v-if="modelName">{{ modelName }}</small>
      </header>
      <div v-if="!messages.length" class="prompt-suggestions">
        <h3>{{ t('从一个问题开始') }}</h3>
        <button v-for="prompt in [t('今日要闻'), t('AI 与开发工具'), t('本周开源精选')]" :key="prompt" class="prompt-button"
          type="button" :disabled="sending" @click="addPrompt(prompt)">{{ prompt }}<SightIcon name="arrow" /></button>
      </div>
      <div v-else ref="chatLog" class="chat-log" role="log" :aria-label="t('对话消息')">
        <article v-for="message in displayedMessages" :key="message.id" class="chat-message" :class="message.role">
          <strong>{{ message.role === 'user' ? t('你') : agentName }}</strong>
          <MarkdownContent v-if="message.role === 'assistant'" :content="message.text" />
          <p v-else>{{ message.text }}</p>
          <small v-if="message.articles.length">{{ t('关联 {count} 篇文章', { count: message.articles.length }) }}</small>
        </article>
      </div>

      <form class="composer" @submit.prevent="send">
        <div v-if="attached.length" class="attachment-list" :aria-label="t('本条消息关联文章')">
          <button v-for="article in attached" :key="article.id" :disabled="sending" class="attachment" type="button"
            :aria-label="t('移除 {title}', { title: article.title })" @click="attached = attached.filter(({ id }) => id !== article.id)">
            <span>{{ article.title }}</span><SightIcon name="close" />
          </button>
        </div>
        <textarea ref="composer" v-model="question" rows="3" maxlength="6000" :aria-label="t('向 Agent 提问')"
          :placeholder="current ? t('继续提问，输入 @ 添加订阅源') : t('想了解什么？输入 @ 添加订阅源')"
          :disabled="sending" @input="onQuestionInput" @keydown.esc.stop="sourcePicker = false"
          @keydown.ctrl.enter.prevent="send" @keydown.meta.enter.prevent="send" />
        <div v-if="sourcePicker" class="source-picker">
          <p v-if="!allSources.length" class="muted">{{ t('暂时没有可用订阅源。') }}</p>
          <button v-for="source in allSources" :key="source.url" type="button" class="text-button" @click="pickSource(source)">
            <SightIcon name="rss" />{{ source.name }}
          </button>
        </div>
        <p v-if="chatError" class="notice error" role="alert">{{ t(chatError) }}</p>
        <p v-if="sending" class="muted" role="status">{{ t('Agent 正在回复…') }}</p>
        <div class="composer-actions">
          <span class="mode-label"><SightIcon name="chat" />{{ t('提问') }}</span>
          <button type="button" class="text-button" :disabled="sending" @click="useSources"><SightIcon name="rss" />{{ t('全部订阅') }}</button>
          <div class="composer-submit">
            <label v-if="!current && agents.length" class="composer-agent">
              <select v-model="agentId" :disabled="sending" :aria-label="t('选择 Agent')">
                <option v-for="agent in agents" :key="agent.id" :value="agent.id">{{ agent.name }}</option>
              </select>
            </label>
            <button v-else-if="!auth.user" class="text-button composer-agent" type="button" @click="emit('login')">{{ t('登录') }}</button>
            <button type="submit" class="send-button" :aria-label="t('发送')" :disabled="sending || !question.trim()"><SightIcon name="send" /></button>
          </div>
        </div>
      </form>
    </section>

    <WorkspaceDialog v-if="configOpen" :label="t('生成阅读清单')" @close="configOpen = false">
      <div class="section-heading">
        <h2>{{ t('生成阅读清单') }}</h2>
        <button class="icon-button" type="button" :aria-label="t('关闭阅读设置')" @click="configOpen = false"><SightIcon name="close" /></button>
      </div>
      <p v-if="configError" class="notice error" role="alert">{{ t(configError) }}
        <button class="text-button accent" type="button" @click="emit('configure')">{{ t('重试') }}</button>
      </p>
      <p v-if="generationError" class="notice error" role="alert">{{ t(generationError) }}</p>
      <form class="stacked-form" @submit.prevent="generate">
        <fieldset :disabled="generating">
          <legend>{{ t('选择信息源') }} <small>{{ t('最多 {count} 个', { count: config?.max_sources || 5 }) }}</small></legend>
          <label v-for="source in allSources" :key="source.url" class="checkbox-row">
            <input v-model="selected" type="checkbox" :value="source.url" />{{ source.name }}
          </label>
        </fieldset>
        <label>{{ t('自定义 RSS / Atom 地址') }} <textarea v-model="customUrls" rows="2" :placeholder="t('每行一个地址')" :disabled="generating" />
        </label>
        <label>{{ t('最多条数') }} <select v-model.number="limit" :disabled="generating">
            <option v-for="count in [5, 10, 20]" :key="count" :value="count">{{ t('{count} 条', { count }) }}</option>
          </select>
        </label>
        <label>{{ t('摘要方式') }} <select v-model="mode" :disabled="generating">
            <option value="feed">{{ t('订阅自带摘要') }}</option>
            <option value="ai" :disabled="!aiAvailable">{{ t('AI 中文摘要') }}{{ aiAvailable ? '' : ' · ' + t('待配置') }}</option>
          </select>
        </label>
        <label>{{ t('阅读需求（可选）') }}
          <textarea v-model="requirement" rows="3" maxlength="1000"
            :placeholder="t('例如：优先关注开源 AI 开发工具，排除硬件促销')"
            :disabled="generating || mode !== 'ai'" />
          <small>{{ t('AI 按需求筛选和排序，可能少于上限；订阅摘要模式保持来源顺序。') }}</small>
        </label>
        <button class="primary" type="submit" :disabled="generating">{{ generating ? t('正在生成…') : t('生成阅读清单') }}</button>
      </form>
    </WorkspaceDialog>
  </div>
</template>
