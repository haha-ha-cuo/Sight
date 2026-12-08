<script setup>
import { ref } from 'vue'

import { t } from '../i18n'
import { userApi } from '../api'

const emit = defineEmits(['done', 'close'])
const register = ref(false)
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await userApi.authenticate(register.value ? 'register' : 'login', {
      username: username.value,
      password: password.value,
    })
    password.value = ''
    emit('done')
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="account-panel auth-panel" :aria-label="t('账号登录')">
    <div class="section-heading">
      <h2>{{ register ? t('创建账号') : t('登录 Sight') }}</h2>
      <button type="button" class="text-button" :disabled="busy" @click="emit('close')">{{ t('关闭') }}</button>
    </div>
    <p class="help">{{ t('登录后可保存 Agent、对话、订阅和阅读记录。') }}</p>
    <p v-if="error" class="notice error" role="alert">{{ t(error) }}</p>
    <form class="auth-form" @submit.prevent="submit">
      <label>{{ t('用户名') }}<input v-model="username" name="username" autocomplete="username" required minlength="3" maxlength="32" pattern="[a-zA-Z0-9_]+" :placeholder="t('英文字母、数字或下划线')" /></label>
      <label>{{ t('密码') }}<input v-model="password" name="password" type="password" :autocomplete="register ? 'new-password' : 'current-password'" required :minlength="register ? 8 : 1" maxlength="128" :placeholder="t('注册密码至少 8 位')" /></label>
      <button class="primary" type="submit" :disabled="busy">{{ busy ? t('处理中…') : register ? t('注册并登录') : t('登录') }}</button>
      <button class="text-button" type="button" :disabled="busy" @click="register = !register; error = ''">{{ register ? t('已有账号，去登录') : t('没有账号，去注册') }}</button>
    </form>
  </section>
</template>
