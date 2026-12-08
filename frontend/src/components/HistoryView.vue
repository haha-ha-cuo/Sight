<script setup>
import { computed, ref, watch } from 'vue'

import { t } from '../i18n'
import { activityEntries, localDateKey } from '../activity'
import { readingApi, auth, conversationApi, digestApi } from '../api'
import { formatTime, safeLink } from '../reading'
import SightIcon from './SightIcon.vue'
import WorkspaceDialog from './WorkspaceDialog.vue'

const props = defineProps({
  conversations: { type: Array, required: true },
  digests: { type: Array, required: true },
  articles: { type: Array, required: true },
  busy: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['open', 'read', 'removed', 'login'])
const search = ref(null)
const query = ref('')
const filter = ref('')
const limit = ref(8)
const error = ref('')
const removing = ref(false)
const target = ref(null)

const entries = computed(() => activityEntries(props.conversations, [], props.articles))
const filtered = computed(() => (filter.value === 'digest' ? activityEntries([], props.digests) : entries.value).filter((entry) => (!filter.value || filter.value === entry.type)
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
  { id: '', label: t('全部') },
  { id: 'conversation', label: t('会话 {count}', { count: props.conversations.length }) },
  { id: 'article', label: t('文章 {count}', { count: props.articles.length }) },
  { id: 'digest', label: t('阅读清单 {count}', { count: props.digests.length }) },
])

function dateLabel(day) {
  const today = new Date()
  const date = formatTime(day + 'T00:00:00', {
    ...(day.slice(0, 4) !== String(today.getFullYear()) ? { year: 'numeric' } : {}),
    month: 'long', day: 'numeric',
  })
  if (localDateKey(today) === day) return t('今天') + ' · ' + date
  today.setDate(today.getDate() - 1)
  return localDateKey(today) === day ? t('昨天') + ' · ' + date : date
}

async function removeEntry() {
  if (removing.value || !target.value) return
  const entry = target.value
  const userId = auth.user?.id
  removing.value = true
  error.value = ''
  try {
    const client = { conversation: conversationApi, article: readingApi, digest: digestApi }[entry.type]
    await client.remove(entry.id)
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
      <div class="heading-with-count"><h1>{{ t('历史') }}</h1><span class="count">{{ entries.length }}</span></div>
      <label class="search-field">
        <SightIcon name="search" />
        <input ref="search" v-model="query" type="search" :aria-label="t('搜索历史')" :placeholder="t('搜索会话或文章')" />
      </label>
    </header>
    <div class="filter-row" :aria-label="t('筛选历史')">
      <button v-for="tab in tabs" :key="tab.id" type="button" :class="{ active: filter === tab.id }"
        :aria-pressed="filter === tab.id" @click="filter = tab.id">{{ tab.label }}</button>
      <small class="timeline-order">{{ t('最近更新') }}</small>
    </div>
    <p v-if="error" class="notice error" role="alert">{{ t(error) }}</p>
    <div v-if="!auth.user" class="empty-result">{{ t('登录后可查看会话和已读文章。') }} <button class="text-button accent" type="button" @click="emit('login')">{{ t('登录') }}</button>
    </div>
    <p v-else-if="loading" class="notice" role="status">{{ t('正在加载历史记录…') }}</p>
    <p v-else-if="!filtered.length" class="empty-result">{{ query || filter ? t('没有匹配的记录。') : t('暂无历史记录。打开文章原文或发起会话后，会显示在这里。') }}</p>
    <div v-if="auth.user && !loading" class="history-timeline" :aria-label="t('历史时间线')">
      <section v-for="[day, daily] in groups" :key="day" class="timeline-group">
        <h2><time :datetime="day">{{ dateLabel(day) }}</time></h2>
        <ol class="timeline-list" :aria-label="dateLabel(day)">
          <li v-for="entry in daily" :key="entry.type + entry.id" class="timeline-entry" :data-type="entry.type">
            <div class="timeline-card">
              <a v-if="entry.type === 'article'" class="record-link" :href="safeLink(entry.url) || undefined"
                target="_blank" rel="noopener noreferrer" @click="emit('read', entry)" @auxclick.middle="emit('read', entry)">
                <span class="record-heading"><span class="record-type">{{ t('文章') }}</span><strong>{{ entry.title }}</strong></span>
                <small>{{ entry.detail }}</small>
              </a>
              <button v-else class="record-link" type="button" :disabled="busy || removing" @click="emit('open', entry)">
                <span class="record-heading">
                  <span class="record-type">{{ entry.type === 'conversation' ? t('会话') : t('阅读清单') }}</span>
                  <strong>{{ entry.title }}</strong>
                </span>
                <small>{{ entry.detail }}</small>
              </button>
              <div class="timeline-actions">
                <time :datetime="entry.time" :title="formatTime(entry.time)">{{ formatTime(entry.time, { hour: '2-digit', minute: '2-digit', hour12: false }) }}</time>
                <div class="timeline-entry-buttons">
                  <button class="text-button danger" type="button" :aria-label="t('删除 {title}', { title: entry.title })"
                    :disabled="busy || removing" @click="target = entry">{{ t('删除') }}</button>
                  <a v-if="entry.type === 'article' && safeLink(entry.url)" class="icon-button" :href="safeLink(entry.url)"
                    target="_blank" rel="noopener noreferrer" :aria-label="t('阅读原文：{title}', { title: entry.title })"
                    @click="emit('read', entry)" @auxclick.middle="emit('read', entry)"><SightIcon name="external" /></a>
                  <button v-else-if="entry.type !== 'article'" class="icon-button" type="button" :aria-label="t('打开：{title}', { title: entry.title })"
                    :disabled="busy || removing" @click="emit('open', entry)"><SightIcon name="arrow" /></button>
                </div>
              </div>
            </div>
          </li>
        </ol>
      </section>
    </div>
    <footer v-if="auth.user && !loading && filtered.length" class="news-footer">
      <span>{{ t('显示 {shown} / {total} 条', { shown: Math.min(limit, filtered.length), total: filtered.length }) }}</span>
      <button v-if="limit < filtered.length" class="text-button accent" type="button" @click="limit += 8">{{ t('加载更多') }}</button>
    </footer>
    <WorkspaceDialog v-if="target" :label="t('删除历史记录')" @close="target = null">
      <h2>{{ t('删除历史记录') }}</h2>
      <p>{{ t('确定删除「{title}」？此操作无法撤销。', { title: target.title }) }}</p>
      <div class="form-actions">
        <button class="text-button" type="button" :disabled="removing" @click="target = null">{{ t('取消') }}</button>
        <button class="primary" type="button" :disabled="removing" @click="removeEntry">{{ t('确认删除') }}</button>
      </div>
    </WorkspaceDialog>
  </section>
</template>
