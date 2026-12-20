<template>
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px">
    <h1 style="font-size: 20px; margin: 0">个人中心</h1>
    <RouterLink to="/publish" class="btn btn-primary btn-sm">＋ 发布新启事</RouterLink>
  </div>

  <div class="tabs" style="margin-top: 16px">
    <button class="tab" :class="{ 'is-on': tab === 'items' }" @click="tab = 'items'">我发布的（{{ myItems.length }}）</button>
    <button class="tab" :class="{ 'is-on': tab === 'claims' }" @click="tab = 'claims'">我的认领申请（{{ myClaims.length }}）</button>
  </div>

  <div v-if="loading" class="loading">正在加载…</div>
  <template v-else>
    <template v-if="tab === 'items'">
      <div v-if="myItems.length" class="grid">
        <ItemCard v-for="item in myItems" :key="item.id" :item="item" />
      </div>
      <div v-else class="empty">你还没有发布过启事，点右上角「发布新启事」开始吧。</div>
    </template>

    <template v-else>
      <div v-if="myClaims.length" class="panel">
        <div v-for="c in myClaims" :key="c.id" class="claim-row">
          <div class="claim-head">
            <RouterLink :to="`/item/${c.item_id}`" style="font-weight: 600">{{ c.item_title }}</RouterLink>
            <span class="status" :class="`pill-${c.status}`">{{ claimLabel[c.status] }}</span>
          </div>
          <p class="claim-note">我的说明：{{ c.note || '（未填写）' }}</p>
          <p class="claim-note">提交时间：{{ formatDate(c.created_at) }}<template v-if="c.decided_at"> · 处理时间：{{ formatDate(c.decided_at) }}</template></p>
        </div>
      </div>
      <div v-else class="empty">你还没有提交过认领申请。</div>
    </template>
  </template>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import ItemCard from '../components/ItemCard.vue'
import { api } from '../api'
import { toast } from '../ui'

const tab = ref('items')
const loading = ref(true)
const myItems = ref([])
const myClaims = ref([])

const claimLabel = { pending: '待处理', approved: '已通过', rejected: '已驳回', completed: '已归还' }

function formatDate(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

onMounted(async () => {
  try {
    const [itemsRes, claimsRes] = await Promise.all([api.items({ mine: 1, page_size: 50 }), api.myClaims()])
    myItems.value = itemsRes.items
    myClaims.value = claimsRes.claims
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    loading.value = false
  }
})
</script>
