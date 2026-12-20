// 全局状态：登录会话与轻提示
// 作者：李其蔓 2024214355
import { reactive } from 'vue'
import { api, writeToken, readToken } from './api'

export const session = reactive({
  user: null,
  ready: false
})

export const toasts = reactive({
  items: []
})

let toastSeed = 0
export function toast(message, kind = 'info') {
  const id = ++toastSeed
  toasts.items.push({ id, message, kind })
  setTimeout(() => {
    const idx = toasts.items.findIndex((t) => t.id === id)
    if (idx >= 0) toasts.items.splice(idx, 1)
  }, 3200)
}

export async function restoreSession() {
  if (session.ready) return
  if (!readToken()) {
    session.ready = true
    return
  }
  try {
    session.user = await api.me()
  } catch (err) {
    writeToken('')
    session.user = null
  } finally {
    session.ready = true
  }
}

export function setSession(payload) {
  writeToken(payload.token)
  session.user = payload.user
}

export async function signOut() {
  try {
    await api.logout()
  } catch (err) {
    /* 无状态令牌：接口失败也直接清本地 */
  }
  writeToken('')
  session.user = null
  toast('已退出登录', 'ok')
}
