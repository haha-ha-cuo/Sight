import { reactive, watch } from 'vue'

const storageKey = 'sight.preferences'
const themes = ['system', 'light', 'dark']
const languages = ['zh-CN', 'en']

function readPreferences() {
  try {
    return JSON.parse(localStorage.getItem(storageKey)) || {}
  } catch {
    return {}
  }
}

const saved = readPreferences()
export const preferences = reactive({
  theme: themes.includes(saved.theme) ? saved.theme : 'system',
  language: languages.includes(saved.language) ? saved.language : 'zh-CN',
})

export function applyPreferences() {
  const systemTheme = window.matchMedia('(prefers-color-scheme: dark)')
  function applyTheme() {
    document.documentElement.dataset.theme = preferences.theme === 'system'
      ? (systemTheme.matches ? 'dark' : 'light') : preferences.theme
  }
  const stop = watch(() => [preferences.theme, preferences.language], () => {
    applyTheme()
    document.documentElement.lang = preferences.language
    try {
      localStorage.setItem(storageKey, JSON.stringify(preferences))
    } catch {
      // 禁用浏览器存储时，本次页面中的偏好仍然生效。
    }
  }, { immediate: true, flush: 'sync' })
  systemTheme.addEventListener('change', applyTheme)
  return () => {
    stop()
    systemTheme.removeEventListener('change', applyTheme)
  }
}
