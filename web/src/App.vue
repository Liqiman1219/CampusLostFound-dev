<template>
  <TopBar />
  <main class="page-shell">
    <router-view />
  </main>
  <footer class="site-foot">
    校园失物招领平台 · 李其蔓 2024214355（班级号 13002403）· 软件工程 实验三 &amp; 四
  </footer>
  <transition-group name="toast" tag="div" class="toast-stack">
    <div v-for="t in toasts.items" :key="t.id" class="toast" :class="`toast-${t.kind}`">{{ t.message }}</div>
  </transition-group>
</template>

<script setup>
import { onMounted } from 'vue'
import TopBar from './components/TopBar.vue'
import { toasts, restoreSession } from './ui'

onMounted(restoreSession)
</script>
