<template>
  <div class="auth-card">
    <div class="auth-tabs">
      <button class="auth-tab" :class="{ 'is-on': mode === 'login' }" @click="mode = 'login'">登录</button>
      <button class="auth-tab" :class="{ 'is-on': mode === 'register' }" @click="mode = 'register'">注册</button>
    </div>

    <form v-if="mode === 'login'" @submit.prevent="submitLogin">
      <div class="field">
        <label>用户名</label>
        <input v-model="loginForm.username" class="input" autocomplete="username" placeholder="例如 chenlu" />
      </div>
      <div class="field">
        <label>密码</label>
        <input v-model="loginForm.password" type="password" class="input" autocomplete="current-password" placeholder="请输入密码" />
      </div>
      <button class="btn btn-primary" style="width: 100%" :disabled="busy">登录</button>
    </form>

    <form v-else @submit.prevent="submitRegister">
      <div class="field">
        <label>用户名（3–20 位字母、数字、下划线）</label>
        <input v-model="regForm.username" class="input" autocomplete="username" placeholder="例如 linxi" />
      </div>
      <div class="field">
        <label>昵称</label>
        <input v-model="regForm.nickname" class="input" placeholder="显示在启事与留言里" />
      </div>
      <div class="field">
        <label>联系电话（选填，便于失主联系）</label>
        <input v-model="regForm.phone" class="input" placeholder="例如 13800001234" />
      </div>
      <div class="field">
        <label>密码（至少 6 位）</label>
        <input v-model="regForm.password" type="password" class="input" autocomplete="new-password" placeholder="请设置密码" />
      </div>
      <button class="btn btn-primary" style="width: 100%" :disabled="busy">注册并登录</button>
    </form>

    <p v-if="needLogin" class="auth-hint">该页面需要登录后访问，请先登录。</p>
    <p class="auth-hint">
      演示账号：普通用户 <code>chenlu</code> / <code>member123</code>；管理员 <code>admin</code> / <code>admin123</code>
    </p>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { setSession, toast } from '../ui'

const route = useRoute()
const router = useRouter()

const mode = ref('login')
const busy = ref(false)
const needLogin = ref(false)
const loginForm = reactive({ username: '', password: '' })
const regForm = reactive({ username: '', nickname: '', phone: '', password: '' })

async function afterAuth(payload, message) {
  setSession(payload)
  toast(message, 'ok')
  const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
  router.push(next)
}

async function submitLogin() {
  if (!loginForm.username || !loginForm.password) {
    toast('请输入用户名和密码', 'err')
    return
  }
  busy.value = true
  try {
    const data = await api.login({ ...loginForm })
    await afterAuth(data, `欢迎回来，${data.user.nickname}`)
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

async function submitRegister() {
  if (!regForm.username || !regForm.nickname || regForm.password.length < 6) {
    toast('请完整填写：用户名、昵称，密码至少 6 位', 'err')
    return
  }
  busy.value = true
  try {
    const data = await api.register({ ...regForm })
    await afterAuth(data, '注册成功，已自动登录')
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  needLogin.value = route.query.need === '1'
  if (route.query.mode === 'register') mode.value = 'register'
})
</script>
