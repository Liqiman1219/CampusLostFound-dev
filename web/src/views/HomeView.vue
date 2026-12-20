<template>
  <section class="hero">
    <div>
      <h1>让每一件遗失物都找回家</h1>
      <p>发布寻物 / 招领启事，线索留言，线上确认认领，线下交接归还。</p>
    </div>
    <div class="hero-stats">
      <div><strong>{{ stats.items_total ?? '—' }}</strong><span>启事总数</span></div>
      <div><strong>{{ stats.by_status?.completed ?? '—' }}</strong><span>已完成归还</span></div>
      <div><strong>{{ stats.completion_rate ?? '—' }}%</strong><span>完成率</span></div>
    </div>
  </section>

  <form class="filter-bar" @submit.prevent="applyFilters">
    <input v-model="q" class="input" placeholder="搜索标题、描述或地点，例如：一卡通 / 图书馆" />
    <div class="seg">
      <button type="button" :class="{ 'is-on': type === '' }" @click="setType('')">全部</button>
      <button type="button" :class="{ 'is-on': type === 'lost' }" @click="setType('lost')">寻物启事</button>
      <button type="button" :class="{ 'is-on': type === 'found' }" @click="setType('found')">招领启事</button>
    </div>
    <select v-model="category" class="input" style="max-width: 150px" @change="applyFilters">
      <option value="">全部分类</option>
      <option v-for="c in categories" :key="c.id" :value="String(c.id)">{{ c.name }}</option>
    </select>
    <button class="btn btn-primary" type="submit">检索</button>
  </form>

  <div v-if="loading" class="loading">正在加载启事…</div>
  <template v-else>
    <div v-if="items.length" class="grid">
      <ItemCard v-for="item in items" :key="item.id" :item="item" />
    </div>
    <div v-else class="empty">没有找到符合条件的启事，换个关键词或分类试试。</div>

    <div v-if="pages > 1" class="pager">
      <button class="btn btn-ghost btn-sm" :disabled="page <= 1" @click="goPage(page - 1)">上一页</button>
      <span>第 {{ page }} / {{ pages }} 页 · 共 {{ total }} 条</span>
      <button class="btn btn-ghost btn-sm" :disabled="page >= pages" @click="goPage(page + 1)">下一页</button>
    </div>
  </template>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ItemCard from '../components/ItemCard.vue'
import { api } from '../api'
import { toast } from '../ui'

const route = useRoute()
const router = useRouter()

const categories = ref([])
const stats = ref({})
const items = ref([])
const total = ref(0)
const pages = ref(1)
const loading = ref(true)

const q = ref('')
const type = ref('')
const category = ref('')
const page = ref(1)

function syncFromQuery() {
  q.value = route.query.q || ''
  type.value = route.query.type || ''
  category.value = route.query.category || ''
  page.value = Number(route.query.page || 1)
}

async function loadList() {
  loading.value = true
  try {
    const data = await api.items({ q: q.value, type: type.value, category_id: category.value, page: page.value, page_size: 9 })
    items.value = data.items
    total.value = data.total
    pages.value = data.pages || 1
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    loading.value = false
  }
}

function pushQuery(next = {}) {
  const query = { ...route.query, q: q.value, type: type.value, category: category.value, page: String(next.page || 1) }
  Object.keys(query).forEach((k) => {
    if (!query[k] || (k === 'type' && false)) delete query[k]
  })
  router.push({ query })
}

function applyFilters() { pushQuery({ page: 1 }) }
function setType(value) { type.value = value; applyFilters() }
function goPage(p) { pushQuery({ page: p }) }

watch(() => route.query, () => { syncFromQuery(); loadList() })

onMounted(async () => {
  syncFromQuery()
  try {
    const [cats, overview] = await Promise.all([api.categories(), api.stats()])
    categories.value = cats.categories
    stats.value = overview
  } catch (err) {
    toast(err.message, 'err')
  }
  await loadList()
})
</script>
