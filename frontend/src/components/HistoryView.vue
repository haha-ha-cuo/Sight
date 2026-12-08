<script setup>
import { computed, ref, watch } from 'vue'

import { activityEntries, localDateKey } from '../activity'
import { auth, conversationApi, digestApi } from '../api'
import { formatTime } from '../reading'
import SightIcon from './SightIcon.vue'
import WorkspaceDialog from './WorkspaceDialog.vue'

const props = defineProps({
  conversations: { type: Array, required: true },
  digests: { type: Array, required: true },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['open', 'removed', 'login'])
const search = ref(null)
const query = ref('')
const filter = ref('')
const limit = ref(8)
const error = ref('')
const removing = ref(false)
const target = ref(null)

const entries = computed(() => activityEntries(props.conversations, props.digests))
const filtered = computed(() => entries.value.filter((entry) => (!filter.value || filter.value === entry.type)
  && [entry.title, entry.detail].some((text) => text.toLowerCase().includes(query.value.trim().toLowerCase()))))
const groups = computed(() => {
  const days = new Map()
  for (const entry of filtered.value.slice(0, limit.value)) {
    const day = localDateKey(entry.time)
    if (!days.has(day)) days.set(day, [])
    days.get(day).push(entry)
  }
  return [...days]
})
const tabs = computed(() => [
  { id: '', label: '全部' },
  { id: 'conversation', label: '会话 ' + props.conversations.length },
  { id: 'digest', label: '阅读清单 ' + props.digests.length },
])

function dateLabel(day) {
  const today = new Date()
  const date = formatTime(day + 'T00:00:00', { month: 'long', day: 'numeric' })
  if (localDateKey(today) === day) return '今天 · ' + date
  today.setDate(today.getDate() - 1)
  return localDateKey(today) === day ? '昨天 · ' + date : date
}

async function removeEntry() {
  if (removing.value || !target.value) return
  const entry = target.value
  const userId = auth.user?.id
  removing.value = true
  error.value = ''
  try {
    await (entry.type === 'conversation' ? conversationApi.remove(entry.id) : digestApi.remove(entry.id))
    if (userId === auth.user?.id) emit('removed', entry)
  } catch (cause) {
    error.value = cause.message
  } finally {
    removing.value = false
    target.value = null
  }
}

watch([query, filter], () => { limit.value = 8 })
defineExpose({ focusSearch: () => search.value?.focus() })
</script>

<template>
  <section class="history-view">
    <header class="section-heading">
      <div class="heading-with-count"><h1>历史</h1><span class="count">{{ entries.length }}</span></div>
      <label class="search-field">
        <SightIcon name="search" />
        <input ref="search" v-model="query" type="search" aria-label="搜索会话或阅读清单" placeholder="搜索会话或阅读清单" />
      </label>
    </header>
    <div class="filter-row" aria-label="筛选历史">
      <button v-for="tab in tabs" :key="tab.id" type="button" :class="{ active: filter === tab.id }"
        :aria-pressed="filter === tab.id" @click="filter = tab.id">{{ tab.label }}</button>
    </div>
    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <div v-if="!auth.user" class="empty-result">登录后可查看会话和阅读清单。
      <button class="text-button accent" type="button" @click="emit('login')">登录</button>
    </div>
    <p v-else-if="!filtered.length" class="empty-result">{{ entries.length ? '没有匹配的记录。' : '暂无历史记录。' }}</p>
    <section v-for="[day, daily] in groups" :key="day" class="timeline-group">
      <h2>{{ dateLabel(day) }}</h2>
      <article v-for="entry in daily" :key="entry.type + entry.id" class="timeline-entry">
        <span class="timeline-icon"><SightIcon :name="entry.type === 'conversation' ? 'chat' : 'news'" /></span>
        <button class="record-link" type="button" :disabled="busy || removing" @click="emit('open', entry)">
          <small>{{ entry.type === 'conversation' ? '会话' : '阅读清单' }} · {{ entry.detail }}</small>
          <strong>{{ entry.title }}</strong>
        </button>
        <time :datetime="entry.time">{{ formatTime(entry.time, { hour: '2-digit', minute: '2-digit' }) }}</time>
        <button class="text-button danger" type="button" :aria-label="'删除 ' + entry.title"
          :disabled="busy || removing" @click="target = entry">删除</button>
      </article>
    </section>
    <footer v-if="filtered.length" class="news-footer">
      <span>显示 {{ Math.min(limit, filtered.length) }} / {{ filtered.length }} 条</span>
      <button v-if="limit < filtered.length" class="text-button accent" type="button" @click="limit += 8">加载更多</button>
    </footer>
    <WorkspaceDialog v-if="target" label="删除历史记录" @close="target = null">
      <h2>删除历史记录</h2>
      <p>确定删除「{{ target.title }}」？此操作无法撤销。</p>
      <div class="form-actions">
        <button class="text-button" type="button" :disabled="removing" @click="target = null">取消</button>
        <button class="primary" type="button" :disabled="removing" @click="removeEntry">确认删除</button>
      </div>
    </WorkspaceDialog>
  </section>
</template>
