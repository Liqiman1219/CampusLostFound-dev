<template>
  <RouterLink :to="`/item/${item.id}`" class="item-card">
    <div class="item-card-head">
      <span class="tag" :class="item.type === 'lost' ? 'tag-lost' : 'tag-found'">
        {{ item.type === 'lost' ? '寻物启事' : '招领启事' }}
      </span>
      <span class="status" :class="`status-${item.status}`">{{ statusLabel[item.status] || item.status }}</span>
    </div>
    <h3 class="item-title">{{ item.title }}</h3>
    <p class="item-meta">
      <span>分类：{{ item.category.name }}</span>
      <span v-if="item.location">地点：{{ item.location }}</span>
    </p>
    <div class="item-card-foot">
      <span>发布者 {{ item.owner.nickname }}</span>
      <span>申请 {{ item.claims_count }} · 线索 {{ item.clues_count }}</span>
    </div>
  </RouterLink>
</template>

<script setup>
defineProps({ item: { type: Object, required: true } })

const statusLabel = {
  published: '展示中',
  claiming: '认领中',
  completed: '已完成',
  closed: '已下架'
}
</script>
