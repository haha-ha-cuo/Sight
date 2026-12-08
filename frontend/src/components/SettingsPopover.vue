<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import { t } from '../i18n'
import { preferences } from '../preferences'
import SightIcon from './SightIcon.vue'

defineProps({
  user: { type: Object, default: null },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['login', 'logout', 'open'])
const open = ref(false)
const anchor = ref(null)
const trigger = ref(null)
const themeSelect = ref(null)
const panel = ref(null)
const panelStyle = ref({})

function positionPanel() {
  if (!open.value || !panel.value) return
  const bounds = anchor.value.getBoundingClientRect()
  const above = bounds.top - 28
  const below = window.innerHeight - bounds.bottom - 28
  const upwards = above >= panel.value.scrollHeight || above > below
  panelStyle.value = {
    top: upwards ? 'auto' : 'calc(100% + 12px)',
    bottom: upwards ? 'calc(100% + 12px)' : 'auto',
    maxHeight: Math.max(0, upwards ? above : below) + 'px',
  }
}

function close(restoreFocus = false) {
  open.value = false
  if (restoreFocus) trigger.value?.focus()
}

async function toggle() {
  open.value = !open.value
  if (open.value) {
    emit('open')
    await nextTick()
    positionPanel()
    themeSelect.value?.focus()
  }
}

function onPointerDown(event) {
  if (!anchor.value?.contains(event.target)) close()
}

function onFocusOut(event) {
  if (event.relatedTarget && !anchor.value?.contains(event.relatedTarget)) close()
}

function accountAction(action) {
  close()
  emit(action)
}

onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown)
  window.addEventListener('resize', positionPanel)
  document.addEventListener('scroll', positionPanel, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerDown)
  window.removeEventListener('resize', positionPanel)
  document.removeEventListener('scroll', positionPanel, true)
})
defineExpose({ close })
</script>

<template>
  <div ref="anchor" class="settings-anchor" @keydown.esc.prevent.stop="close(true)" @focusout="onFocusOut">
    <button ref="trigger" class="text-button" type="button" :aria-expanded="open"
      aria-controls="settings-popover" @click="toggle"><SightIcon name="settings" />{{ t('设置') }}</button>
    <section v-if="open" id="settings-popover" ref="panel" class="settings-popover" :style="panelStyle" role="region" aria-labelledby="settings-heading">
      <header>
        <h2 id="settings-heading">{{ t('设置') }}</h2>
        <button class="icon-button" type="button" :aria-label="t('关闭设置')" @click="close(true)"><SightIcon name="close" /></button>
      </header>
      <label class="setting-row">
        <span><SightIcon name="theme" />{{ t('外观') }}</span>
        <select ref="themeSelect" v-model="preferences.theme">
          <option value="system">{{ t('跟随系统') }}</option>
          <option value="light">{{ t('浅色') }}</option>
          <option value="dark">{{ t('深色') }}</option>
        </select>
      </label>
      <label class="setting-row">
        <span><SightIcon name="language" />{{ t('界面语言') }}</span>
        <select v-model="preferences.language">
          <option value="zh-CN">简体中文</option>
          <option value="en">English</option>
        </select>
      </label>
      <p class="settings-hint">{{ t('偏好自动保存在此浏览器中。') }}</p>
      <footer class="settings-account">
        <span class="muted">{{ user ? user.username : t('访客模式') }}</span>
        <button v-if="user" class="text-button danger" type="button" :disabled="busy" @click="accountAction('logout')">{{ t('退出登录') }}</button>
        <button v-else class="text-button accent" type="button" @click="accountAction('login')">{{ t('登录 / 注册') }}</button>
      </footer>
    </section>
  </div>
</template>
