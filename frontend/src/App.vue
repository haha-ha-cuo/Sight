<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'

import { agentApi, auth, conversationApi, digestApi, initAuth, sourceApi, userApi } from './api'
import AuthPanel from './components/AuthPanel.vue'
import HistoryView from './components/HistoryView.vue'
import ManagementView from './components/ManagementView.vue'
import ProfileView from './components/ProfileView.vue'
import ReadingDesk from './components/ReadingDesk.vue'
import SightIcon from './components/SightIcon.vue'
import WorkspaceDialog from './components/WorkspaceDialog.vue'
import { demoDigest } from './reading'

const page = ref('reading')
const dialog = ref('')
const subscriptionOpen = ref(false)
const accountLoading = ref(false)
const accountError = ref('')
const agents = ref([])
const sources = ref([])
const digests = ref([])
const conversations = ref([])
const digest = ref(demoDigest)
const config = ref(null)
const configError = ref('')
const pageError = ref('')
const pageBusy = ref(false)
const historyView = ref(null)
const sourceManagement = ref(null)
const readingDesk = ref(null)

const navigation = computed(() => [
  { id: 'reading', label: '资讯动态', icon: 'news', count: digest.value.articles.length },
  { id: 'agents', label: 'Agent 管理', icon: 'agent', count: agents.value.length },
  { id: 'history', label: '历史', icon: 'history', count: digests.value.length + conversations.value.length },
  { id: 'sources', label: '订阅管理', icon: 'rss', count: sources.value.length },
])
const username = computed(() => auth.user?.username || '访客')
const authKey = computed(() => auth.user?.id || 'guest')

async function loadConfig() {
  try {
    config.value = await digestApi.config()
    configError.value = ''
  } catch (error) {
    configError.value = error.message
  }
}

async function loadAccount() {
  const userId = auth.user?.id
  if (!userId || accountLoading.value) return
  accountLoading.value = true
  accountError.value = ''
  const lists = [
    [agentApi.list(), 'agents', agents],
    [sourceApi.list(), 'sources', sources],
    [digestApi.list(), 'digests', digests],
    [conversationApi.list(), 'conversations', conversations],
  ]
  try {
    const results = await Promise.allSettled(lists.map(([request]) => request))
    if (userId !== auth.user?.id) return
    results.forEach((result, index) => {
      const [, key, target] = lists[index]
      if (result.status === 'fulfilled') target.value = result.value[key]
      else accountError.value = result.reason.message
    })
  } finally {
    if (userId === auth.user?.id) accountLoading.value = false
  }
}

function navigate(target) {
  subscriptionOpen.value = false
  page.value = target
  pageError.value = ''
}

async function searchHistory() {
  navigate('history')
  await nextTick()
  historyView.value?.focusSearch()
}

async function addSubscription() {
  navigate('sources')
  if (!auth.user) {
    await openLogin()
    return
  }
  await nextTick()
  sourceManagement.value?.startCreate()
}

async function openEntry(entry) {
  if (pageBusy.value) return
  const userId = auth.user?.id
  pageBusy.value = true
  pageError.value = ''
  try {
    const data = await (entry.type === 'conversation' ? conversationApi.get(entry.id) : digestApi.get(entry.id))
    if (userId !== auth.user?.id) return
    if (entry.type === 'digest') digest.value = data
    navigate('reading')
    await nextTick()
    readingDesk.value?.restore(entry.type === 'conversation' ? data : null)
  } catch (error) {
    if (userId === auth.user?.id) pageError.value = error.message
  } finally {
    if (userId === auth.user?.id) pageBusy.value = false
  }
}

function saveEntry(target, value) {
  const index = target.findIndex(({ id }) => id === value.id)
  if (index < 0) target.unshift(value)
  else target.splice(index, 1, value)
}

function setDigest(value) {
  digest.value = value
  if (value.id) saveEntry(digests.value, {
    id: value.id, count: value.articles.length, created_at: value.generated_at,
    overview: value.overview, demo: value.demo,
  })
}

function showDemo() {
  setDigest(demoDigest)
  readingDesk.value?.showNews()
  navigate('reading')
}

function updateConversation(value) {
  saveEntry(conversations.value, value.conversation)
}

function saveManaged(kind, entry) {
  saveEntry(kind === 'agents' ? agents.value : sources.value, entry)
}

function removeManaged(kind, id) {
  const entries = kind === 'agents' ? agents : sources
  entries.value = entries.value.filter((item) => item.id !== id)
}

function forgetEntry(entry) {
  if (entry.type === 'conversation') {
    conversations.value = conversations.value.filter(({ id }) => id !== entry.id)
    readingDesk.value?.forgetConversation(entry.id)
  } else {
    digests.value = digests.value.filter(({ id }) => id !== entry.id)
    if (digest.value.id === entry.id) digest.value = demoDigest
  }
}

async function openLogin() {
  pageError.value = ''
  try {
    if (!auth.csrfToken) await initAuth()
    dialog.value = 'login'
  } catch (error) {
    pageError.value = error.message
  }
}

async function logout() {
  if (pageBusy.value) return
  pageBusy.value = true
  try {
    await userApi.logout()
    dialog.value = ''
  } catch (error) {
    pageError.value = error.message
  } finally {
    pageBusy.value = false
  }
}

watch(() => auth.user?.id, () => {
  agents.value = []
  sources.value = []
  digests.value = []
  conversations.value = []
  digest.value = demoDigest
  accountLoading.value = false
  accountError.value = ''
  pageBusy.value = false
  pageError.value = ''
  subscriptionOpen.value = false
  dialog.value = ''
  if (auth.user) loadAccount()
  else navigate('reading')
})

onMounted(() => {
  loadConfig()
  initAuth().catch((error) => { pageError.value = error.message })
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar" aria-label="Sight 工作台">
      <button class="profile-link" type="button" @click="auth.user ? navigate('profile') : openLogin()">
        <span class="avatar">{{ auth.user ? username.charAt(0).toUpperCase() : 'S' }}</span>
        <span><strong>{{ auth.user ? username : 'Sight' }}</strong><small>{{ auth.user ? '@' + username : '登录 / 注册' }}</small></span>
      </button>

      <div class="sidebar-stats">
        <div class="subscription-anchor" @keydown.esc.prevent.stop="subscriptionOpen = false">
          <button class="text-button" type="button" :aria-expanded="subscriptionOpen" aria-controls="subscription-popover"
            @click="subscriptionOpen = !subscriptionOpen">
            <SightIcon name="rss" />{{ sources.length }} 订阅<SightIcon class="chevron" name="chevron" />
          </button>
          <section v-if="subscriptionOpen" id="subscription-popover" class="subscription-popover">
            <header>
              <strong>我的订阅 <span class="count">{{ sources.length }}</span></strong>
              <button type="button" class="icon-button" aria-label="添加订阅" @click="addSubscription"><SightIcon name="plus" /></button>
              <button type="button" class="icon-button" aria-label="关闭订阅浮层" @click="subscriptionOpen = false"><SightIcon name="close" /></button>
            </header>
            <p v-if="!sources.length" class="muted">{{ auth.user ? '还没有订阅。' : '登录后可保存订阅。' }}</p>
            <ul v-else>
              <li v-for="source in sources" :key="source.id">
                <button type="button" class="text-button" @click="navigate('sources')">{{ source.name }}</button>
              </li>
            </ul>
            <button type="button" class="text-button accent" @click="navigate('sources')">管理订阅 <SightIcon name="arrow" /></button>
          </section>
        </div>
        <button class="text-button" type="button" @click="searchHistory"><SightIcon name="news" />{{ digests.length }} 阅读</button>
      </div>

      <button class="history-search" type="button" @click="searchHistory"><SightIcon name="search" />搜索历史</button>
      <nav class="workspace-nav" aria-label="工作台导航">
        <button v-for="item in navigation" :key="item.id" type="button" class="nav-link"
          :aria-current="page === item.id ? 'page' : undefined" @click="navigate(item.id)">
          <SightIcon :name="item.icon" /><span>{{ item.label }}</span><span class="count">{{ item.count }}</span>
        </button>
      </nav>
      <div class="sidebar-footer">
        <button class="text-button" type="button" @click="dialog = 'settings'"><SightIcon name="settings" />设置</button>
        <button class="text-button muted" type="button" @click="showDemo">示例</button>
      </div>
    </aside>

    <main class="workspace-main" :aria-busy="pageBusy">
      <p v-if="pageError" class="notice error" role="alert">{{ pageError }}</p>
      <p v-if="accountError" class="notice error" role="alert">{{ accountError }}
        <button type="button" class="text-button accent" @click="loadAccount">重试</button>
      </p>
      <p v-if="accountLoading" class="muted" role="status">正在加载工作台…</p>

      <ReadingDesk v-show="page === 'reading'" :key="authKey" ref="readingDesk" :digest="digest"
        :config="config" :config-error="configError" :agents="agents" :sources="sources" :active="page === 'reading'"
        @digest="setDigest" @conversation="updateConversation" @login="openLogin" @configure="loadConfig"
        @history="navigate('history')" @agents="navigate('agents')" />
      <ManagementView v-show="page === 'agents'" :key="authKey + 'agents'" kind="agents"
        :entries="agents" :conversations="conversations" :active="page === 'agents'"
        :loading="accountLoading" @login="openLogin" @saved="saveManaged" @removed="removeManaged" />
      <ManagementView v-show="page === 'sources'" :key="authKey + 'sources'" ref="sourceManagement" kind="sources"
        :entries="sources" :conversations="conversations" :active="page === 'sources'"
        :loading="accountLoading" @login="openLogin" @saved="saveManaged" @removed="removeManaged" />
      <HistoryView v-if="page === 'history'" ref="historyView" :digests="digests" :conversations="conversations"
        :busy="pageBusy" @open="openEntry" @removed="forgetEntry" @login="openLogin" />
      <ProfileView v-if="page === 'profile'" :sources="sources" :agents="agents" :digests="digests"
        :conversations="conversations" @navigate="navigate" @open="openEntry" />
    </main>

    <WorkspaceDialog v-if="dialog === 'login'" label="登录或注册" @close="dialog = ''">
      <AuthPanel @close="dialog = ''" @done="dialog = ''" />
    </WorkspaceDialog>
    <WorkspaceDialog v-if="dialog === 'settings'" label="设置" @close="dialog = ''">
      <div class="section-heading">
        <h2>设置</h2>
        <button class="icon-button" aria-label="关闭设置" type="button" @click="dialog = ''"><SightIcon name="close" /></button>
      </div>
      <p class="muted">{{ auth.user ? '当前账号：' + username : '当前使用访客模式。' }}</p>
      <button v-if="auth.user" class="secondary" type="button" :disabled="pageBusy" @click="logout">退出登录</button>
      <button v-else class="primary" type="button" @click="openLogin">登录 / 注册</button>
    </WorkspaceDialog>
  </div>
</template>
