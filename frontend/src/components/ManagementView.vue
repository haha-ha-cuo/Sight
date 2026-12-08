<script setup>
import { computed, nextTick, ref, watch } from 'vue'

import { t } from '../i18n'
import { agentApi, auth, sourceApi } from '../api'
import SightIcon from './SightIcon.vue'
import WorkspaceDialog from './WorkspaceDialog.vue'

const props = defineProps({
  kind: { type: String, required: true },
  entries: { type: Array, required: true },
  conversations: { type: Array, required: true },
  active: { type: Boolean, required: true },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['login', 'saved', 'removed'])
const isAgent = props.kind === 'agents'
const client = isAgent ? agentApi : sourceApi
const heading = computed(() => t(isAgent ? 'Agent 管理' : '订阅管理'))
const createLabel = computed(() => t(isAgent ? '创建 Agent' : '添加订阅'))
const query = ref('')
const editingId = ref('')
const form = ref(null)
const formHeading = ref(null)
const importInput = ref(null)
const pending = ref(false)
const error = ref('')
const status = ref('')
const confirmDelete = ref(false)

const filtered = computed(() => props.entries.filter((entry) => {
  const haystack = [entry.name, entry.url, entry.model, entry.provider].filter(Boolean).join(' ')
  return haystack.toLowerCase().includes(query.value.trim().toLowerCase())
}))
const current = computed(() => props.entries.find(({ id }) => id === editingId.value))
const providerName = (provider) => provider === 'deepseek' ? 'DeepSeek' : t('阿里云百炼')
const conversationCount = (agent) => props.conversations.filter((chat) => chat.agent_id === agent.id).length

function edit(entry, focus = true) {
  editingId.value = entry.id
  form.value = isAgent
    ? { name: entry.name, provider: entry.provider, model: entry.model, system_prompt: entry.system_prompt }
    : { name: entry.name, url: entry.url }
  error.value = ''
  status.value = ''
  if (focus) nextTick(() => formHeading.value?.focus())
}

function startCreate() {
  if (!auth.user) {
    emit('login')
    return
  }
  if (pending.value || props.loading) return
  editingId.value = ''
  form.value = isAgent
    ? { name: '', provider: 'deepseek', model: 'deepseek-flash', system_prompt: '你是中文资讯助手，回答简洁、准确。' }
    : { name: '', url: '' }
  error.value = ''
  status.value = ''
  nextTick(() => formHeading.value?.focus())
}

function cancel() {
  if (current.value) edit(current.value, false)
  else form.value = null
  status.value = ''
  error.value = ''
}

async function save() {
  if (pending.value || !auth.user) return
  const userId = auth.user.id
  pending.value = true
  error.value = ''
  status.value = ''
  try {
    const data = await client.save(form.value, editingId.value)
    if (userId !== auth.user?.id) return
    const entry = isAgent ? data.agent : data.source
    edit(entry, false)
    emit('saved', props.kind, entry)
    status.value = '已保存。'
  } catch (cause) {
    error.value = cause.message
  } finally {
    pending.value = false
  }
}

async function remove() {
  if (pending.value || !current.value) return
  const userId = auth.user?.id
  const id = current.value.id
  pending.value = true
  error.value = ''
  try {
    await client.remove(id)
    if (userId !== auth.user?.id) return
    form.value = null
    editingId.value = ''
    emit('removed', props.kind, id)
    status.value = isAgent ? '已删除 Agent。' : '已取消订阅。'
  } catch (cause) {
    error.value = cause.message
  } finally {
    confirmDelete.value = false
    pending.value = false
  }
}

async function importOpml(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file || pending.value || !auth.user) return
  const userId = auth.user.id
  pending.value = true
  error.value = ''
  status.value = ''
  try {
    const opml = new DOMParser().parseFromString(await file.text(), 'application/xml')
    const outlines = [...opml.querySelectorAll('outline[xmlUrl]')]
    if (opml.querySelector('parsererror') || !outlines.length || outlines.length > 50) {
      throw new Error('请选择包含 1–50 个订阅源的有效 OPML 文件。')
    }
    let added = 0
    let skipped = 0
    const failures = []
    for (const outline of outlines) {
      if (userId !== auth.user?.id) return
      const url = outline.getAttribute('xmlUrl').trim()
      const name = (outline.getAttribute('text') || outline.getAttribute('title') || url).trim().slice(0, 80)
      try {
        const { source } = await sourceApi.save({ name, url })
        if (userId !== auth.user?.id) return
        emit('saved', props.kind, source)
        added += 1
      } catch (cause) {
        if (cause.status === 409) skipped += 1
        else failures.push(name + '：' + cause.message)
      }
    }
    status.value = t('已导入 {added} 个订阅，跳过 {skipped} 个重复地址。', { added, skipped })
    if (failures.length) error.value = failures.join('\n')
  } catch (cause) {
    error.value = cause.message
  } finally {
    pending.value = false
  }
}

watch(() => props.entries, (entries) => {
  if (!form.value && entries.length) edit(entries[0], false)
}, { immediate: true })

defineExpose({ startCreate })
</script>

<template>
  <div class="split-layout management-layout">
    <section>
      <header class="section-heading">
        <div class="heading-with-count"><h1>{{ heading }}</h1><span class="count">{{ entries.length }}</span></div>
        <button class="primary" type="button" :disabled="pending || loading" @click="startCreate">
          <SightIcon name="plus" />{{ createLabel }}
        </button>
      </header>
      <label class="search-field">
        <SightIcon name="search" />
        <input v-model="query" type="search" :aria-label="isAgent ? t('搜索 Agent') : t('搜索名称或源地址')"
          :placeholder="isAgent ? t('搜索 Agent') : t('搜索名称或源地址')" />
      </label>
      <div class="filter-row"><span class="active">{{ isAgent ? t('全部 Agent') : t('全部订阅') }}</span></div>
      <p v-if="!auth.user" class="empty-result">{{ t('登录后可管理{kind}。', { kind: isAgent ? ' Agent' : t('订阅') }) }}</p>
      <p v-else-if="!loading && !filtered.length" class="empty-result">
        {{ query ? t('没有匹配的结果。') : isAgent ? t('还没有 Agent。') : t('还没有订阅。') }}
      </p>
      <button v-for="entry in filtered" :key="entry.id" class="management-row" type="button"
        :class="{ active: editingId === entry.id }" :aria-pressed="editingId === entry.id"
        :disabled="pending" @click="edit(entry)">
        <strong><SightIcon :name="isAgent ? 'agent' : 'rss'" />{{ entry.name }}</strong>
        <small>{{ isAgent ? providerName(entry.provider) + ' · ' + entry.model : entry.url }}</small>
        <small v-if="isAgent">{{ t('{count} 个会话', { count: conversationCount(entry) }) }}</small>
      </button>
      <footer v-if="auth.user" class="news-footer">
        <span>{{ t(isAgent ? '{count} 个 Agent' : '{count} 个订阅源', { count: filtered.length }) }}</span>
        <template v-if="!isAgent">
          <input ref="importInput" type="file" accept=".opml,.xml" hidden @change="importOpml" />
          <button class="text-button accent" type="button" :disabled="pending || loading" @click="importInput?.click()">{{ t('导入 OPML') }}</button>
        </template>
      </footer>
    </section>
    <section v-if="auth.user" class="management-detail">
      <h2 ref="formHeading" tabindex="-1">{{ current ? (isAgent ? t('编辑 Agent') : t('订阅详情')) : createLabel }}</h2>
      <p v-if="current" class="muted">{{ current.name }}</p>
      <p v-if="error" class="notice error" role="alert">{{ t(error) }}</p>
      <p v-if="status" class="notice" role="status">{{ t(status) }}</p>
      <form v-if="form" class="stacked-form" @submit.prevent="save">
        <fieldset :disabled="pending || loading">
          <label>{{ t('名称') }}<input v-model="form.name" required :maxlength="isAgent ? 60 : 80" /></label>
          <template v-if="isAgent">
            <label>{{ t('服务商') }} <select v-model="form.provider" @change="form.model = form.provider === 'deepseek' ? 'deepseek-flash' : 'qwen-plus'">
                <option value="deepseek">DeepSeek</option>
                <option value="dashscope">{{ t('阿里云百炼') }}</option>
              </select>
            </label>
            <label>{{ t('模型') }}<input v-model="form.model" required maxlength="100" /></label>
            <label>{{ t('系统提示词') }}<textarea v-model="form.system_prompt" rows="7" required maxlength="4000" /></label>
            <small class="character-count">{{ form.system_prompt.length }} / 4000</small>
            <p class="muted">{{ t('修改仅影响新对话。') }}</p>
          </template>
          <label v-else>{{ t('RSS 地址') }}<input v-model="form.url" type="url" required maxlength="2048" /></label>
          <div class="form-actions">
            <button class="text-button" type="button" @click="cancel">{{ t('取消') }}</button>
            <button class="primary" type="submit">{{ pending ? t('处理中…') : current ? t('保存修改') : t('保存') }}</button>
          </div>
        </fieldset>
      </form>
      <button v-if="current" class="text-button danger" type="button" :disabled="pending" @click="confirmDelete = true">
        {{ isAgent ? t('删除 Agent') : t('取消订阅') }}
      </button>
    </section>
    <WorkspaceDialog v-if="active && confirmDelete" :label="isAgent ? t('删除 Agent') : t('取消订阅')" @close="confirmDelete = false">
      <h2>{{ isAgent ? t('删除 Agent') : t('取消订阅') }}</h2>
      <p>{{ t('确定移除「{name}」？', { name: current?.name }) }} {{ isAgent ? t('已有对话会保留。') : '' }}</p>
      <div class="form-actions">
        <button class="text-button" type="button" :disabled="pending" @click="confirmDelete = false">{{ t('返回') }}</button>
        <button class="primary" type="button" :disabled="pending" @click="remove">{{ t('确认移除') }}</button>
      </div>
    </WorkspaceDialog>
  </div>
</template>
