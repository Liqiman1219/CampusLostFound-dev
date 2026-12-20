<template>
  <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
    <h1 style="font-size: 20px; margin: 0">数据概览</h1>
    <button class="btn btn-ghost btn-sm" @click="load">刷新</button>
  </div>

  <div v-if="loading" class="loading">正在统计…</div>
  <template v-else-if="data">
    <div class="stat-cards">
      <div class="stat-card"><span>启事总数</span><strong>{{ data.items_total }}</strong></div>
      <div class="stat-card"><span>已完成归还</span><strong>{{ data.by_status.completed }}</strong></div>
      <div class="stat-card"><span>完成率</span><strong>{{ data.completion_rate }}%</strong></div>
      <div class="stat-card"><span>待处理认领申请</span><strong>{{ data.claims_pending }}</strong></div>
    </div>

    <div class="detail-grid">
      <div>
        <div class="panel">
          <h2>启事状态分布</h2>
          <div v-for="row in statusRows" :key="row.key" class="bar-row">
            <span>{{ row.label }}</span>
            <div class="bar-track"><div class="bar-fill" :class="{ amber: row.key === 'claiming' }" :style="{ width: pct(row.value) }"></div></div>
            <strong style="text-align: right">{{ row.value }}</strong>
          </div>
        </div>

        <div class="panel">
          <h2>分类分布</h2>
          <div v-for="row in data.by_category" :key="row.name" class="bar-row">
            <span>{{ row.name }}</span>
            <div class="bar-track"><div class="bar-fill" :style="{ width: pct(row.count) }"></div></div>
            <strong style="text-align: right">{{ row.count }}</strong>
          </div>
        </div>

        <div class="panel">
          <h2>最新发布的启事</h2>
          <table class="table">
            <thead><tr><th>标题</th><th>类型</th><th>状态</th><th>发布者</th></tr></thead>
            <tbody>
              <tr v-for="it in data.latest_items" :key="it.id">
                <td><RouterLink :to="`/item/${it.id}`" style="color: var(--primary-deep)">{{ it.title }}</RouterLink></td>
                <td>{{ it.type === 'lost' ? '寻物' : '招领' }}</td>
                <td>{{ statusLabel[it.status] }}</td>
                <td>{{ it.owner.nickname }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <aside>
        <div class="panel">
          <h2>类型与互动</h2>
          <div class="bar-row">
            <span>寻物启事</span>
            <div class="bar-track"><div class="bar-fill amber" :style="{ width: pct(data.by_type.lost) }"></div></div>
            <strong style="text-align: right">{{ data.by_type.lost }}</strong>
          </div>
          <div class="bar-row">
            <span>招领启事</span>
            <div class="bar-track"><div class="bar-fill" :style="{ width: pct(data.by_type.found) }"></div></div>
            <strong style="text-align: right">{{ data.by_type.found }}</strong>
          </div>
          <table class="table" style="margin-top: 14px">
            <tbody>
              <tr><td>认领申请总数</td><td style="text-align: right"><strong>{{ data.claims_total }}</strong></td></tr>
              <tr><td>其中待处理</td><td style="text-align: right"><strong>{{ data.claims_pending }}</strong></td></tr>
              <tr><td>线索留言总数</td><td style="text-align: right"><strong>{{ data.clues_total }}</strong></td></tr>
            </tbody>
          </table>
        </div>
      </aside>
    </div>
  </template>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { toast } from '../ui'

const data = ref(null)
const loading = ref(true)

const statusLabel = { published: '展示中', claiming: '认领中', completed: '已完成', closed: '已下架' }
const statusRows = computed(() => {
  if (!data.value) return []
  const s = data.value.by_status
  return [
    { key: 'published', label: '展示中', value: s.published },
    { key: 'claiming', label: '认领中', value: s.claiming },
    { key: 'completed', label: '已完成', value: s.completed },
    { key: 'closed', label: '已下架', value: s.closed }
  ]
})

function pct(value) {
  const max = Math.max(1, data.value?.items_total || 1)
  return `${Math.round((value / max) * 100)}%`
}

async function load() {
  loading.value = true
  try {
    data.value = await api.stats()
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
