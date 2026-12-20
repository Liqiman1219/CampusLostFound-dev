// 路由表与登录守卫
// 作者：李其蔓 2024214355（班级号 13002403）
import { createRouter, createWebHistory } from 'vue-router'
import { restoreSession, session } from './ui'

const routes = [
  { path: '/', name: 'home', component: () => import('./views/HomeView.vue') },
  { path: '/item/:id', name: 'detail', component: () => import('./views/DetailView.vue') },
  { path: '/auth', name: 'auth', component: () => import('./views/AuthView.vue') },
  { path: '/publish', name: 'publish', component: () => import('./views/PublishView.vue'), meta: { auth: true } },
  { path: '/edit/:id', name: 'edit', component: () => import('./views/PublishView.vue'), meta: { auth: true } },
  { path: '/mine', name: 'mine', component: () => import('./views/MineView.vue'), meta: { auth: true } },
  { path: '/stats', name: 'stats', component: () => import('./views/StatsView.vue'), meta: { auth: true, admin: true } },
  { path: '/:pathMatch(.*)*', name: 'notfound', component: () => import('./views/NotFoundView.vue') }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach(async (to) => {
  if (!session.ready) await restoreSession()
  if (to.meta.auth && !session.user) {
    return { name: 'auth', query: { next: to.fullPath, need: '1' } }
  }
  if (to.meta.admin && !(session.user && session.user.is_admin)) {
    return { name: 'home' }
  }
  return true
})

export default router
