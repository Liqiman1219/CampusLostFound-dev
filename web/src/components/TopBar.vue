<template>
  <header class="topbar">
    <div class="topbar-inner">
      <RouterLink to="/" class="brand">
        <span class="brand-mark">拾</span>
        <span class="brand-text">
          <strong>拾光</strong>
          <small>校园失物招领平台</small>
        </span>
      </RouterLink>

      <nav class="nav">
        <RouterLink to="/" class="nav-link" exact-active-class="is-active">首页</RouterLink>
        <RouterLink v-if="session.user" to="/publish" class="nav-link" active-class="is-active">发布启事</RouterLink>
        <RouterLink v-if="session.user" to="/mine" class="nav-link" active-class="is-active">我的</RouterLink>
        <RouterLink v-if="session.user && session.user.is_admin" to="/stats" class="nav-link" active-class="is-active">数据概览</RouterLink>
      </nav>

      <div class="nav-user">
        <template v-if="session.user">
          <span class="user-chip" :title="session.user.username">
            <span class="user-dot"></span>{{ session.user.nickname }}
            <em v-if="session.user.is_admin">管理员</em>
          </span>
          <button class="btn btn-ghost btn-sm" @click="handleSignOut">退出</button>
        </template>
        <RouterLink v-else to="/auth" class="btn btn-primary btn-sm">登录 / 注册</RouterLink>
      </div>
    </div>
  </header>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { session, signOut } from '../ui'

const router = useRouter()
async function handleSignOut() {
  await signOut()
  router.push({ name: 'home' })
}
</script>
