<script setup>
import { computed } from 'vue'

import { t } from '../i18n'
import { activityEntries, localDateKey } from '../activity'
import { formatTime, safeLink } from '../reading'

const props = defineProps({
  sources: { type: Array, required: true },
  agents: { type: Array, required: true },
  conversations: { type: Array, required: true },
  digests: { type: Array, required: true },
  articles: { type: Array, required: true },
})
const emit = defineEmits(['navigate', 'open', 'read'])
const statistics = computed(() => [
  { label: '订阅', count: props.sources.length, page: 'sources' },
  { label: 'Agent', count: props.agents.length, page: 'agents' },
  { label: '会话', count: props.conversations.length, page: 'history' },
  { label: '已读文章', count: props.articles.length, page: 'history' },
])
const recent = computed(() => activityEntries(props.conversations, [], props.articles).slice(0, 5))
const calendar = computed(() => {
  const counts = new Map()
  for (const article of props.articles) {
    const day = localDateKey(article.read_at)
    counts.set(day, (counts.get(day) || 0) + 1)
  }
  const today = new Date()
  const start = new Date(today)
  start.setDate(start.getDate() - 364)
  const firstColumn = new Date(start)
  firstColumn.setDate(firstColumn.getDate() - (firstColumn.getDay() + 6) % 7)
  return Array.from({ length: 371 }, (_, index) => {
    const date = new Date(firstColumn)
    date.setDate(date.getDate() + index)
    const day = localDateKey(date)
    return { day, count: counts.get(day) || 0, hidden: date < start || date > today }
  })
})
const total = computed(() => calendar.value.reduce((sum, day) => sum + (day.hidden ? 0 : day.count), 0))
</script>

<template>
  <section class="profile-view">
    <header class="section-heading"><h1>{{ t('用户主页') }}</h1></header>
    <div class="profile-stats">
      <button v-for="item in statistics" :key="item.label" type="button" @click="emit('navigate', item.page)">
        <strong>{{ item.count }}</strong><span>{{ t(item.label) }}</span>
      </button>
    </div>
    <section class="reading-activity">
      <h2>{{ t('阅读活动') }}</h2>
      <p class="muted">{{ t('过去一年 · 打开过 {count} 篇文章，按最近阅读日期统计', { count: total }) }}</p>
      <div class="heatmap" aria-hidden="true">
        <span v-for="day in calendar" :key="day.day" class="heatmap-day" :class="{ hidden: day.hidden }"
          :data-level="Math.min(4, day.count)" :title="day.day + ' · ' + t('{count} 篇文章', { count: day.count })" />
      </div>
      <div class="heatmap-legend" aria-hidden="true">{{ t('少') }} <span v-for="level in [0, 1, 2, 3, 4]" :key="level" class="heatmap-day" :data-level="level" />{{ t('多') }} </div>
    </section>
    <section>
      <div class="section-heading">
        <h2>{{ t('近期活动') }}</h2>
        <button class="text-button accent" type="button" @click="emit('navigate', 'history')">{{ t('查看全部') }}</button>
      </div>
      <p v-if="!recent.length" class="empty-result">{{ t('打开文章原文或发起对话后，会在这里显示。') }}</p>
      <article v-for="entry in recent" :key="entry.type + entry.id" class="profile-entry">
        <small>{{ entry.type === 'conversation' ? t('继续对话') : t('已读文章') }}</small>
        <a v-if="entry.type === 'article'" class="record-link" :href="safeLink(entry.url) || undefined"
          target="_blank" rel="noopener noreferrer" @click="emit('read', entry)" @auxclick.middle="emit('read', entry)">
          <strong>{{ entry.title }}</strong><small>{{ entry.detail }}</small>
        </a>
        <button v-else class="record-link" type="button" @click="emit('open', entry)">
          <strong>{{ entry.title }}</strong><small>{{ entry.detail }}</small>
        </button>
        <time :datetime="entry.time">{{ formatTime(entry.time) }}</time>
      </article>
    </section>
  </section>
</template>
