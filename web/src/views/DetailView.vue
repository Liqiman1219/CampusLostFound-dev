<template>
  <div v-if="loading" class="loading">正在加载启事详情…</div>
  <div v-else-if="!item" class="empty">启事不存在或已被删除。</div>
  <div v-else class="detail-grid">
    <div>
      <div class="panel">
        <div class="item-card-head">
          <span class="tag" :class="item.type === 'lost' ? 'tag-lost' : 'tag-found'">
            {{ item.type === 'lost' ? '寻物启事' : '招领启事' }}
          </span>
          <span class="status" :class="`status-${item.status}`">{{ statusLabel[item.status] }}</span>
        </div>
        <h1 class="detail-title">{{ item.title }}</h1>
        <dl class="kv">
          <dt>分类</dt><dd>{{ item.category.name }}</dd>
          <dt>地点</dt><dd>{{ item.location || '未填写' }}</dd>
          <dt>发生日期</dt><dd>{{ item.happened_at || '未填写' }}</dd>
          <dt>发布者</dt><dd>{{ item.owner.nickname }}<template v-if="item.owner.phone"> · {{ item.owner.phone }}</template></dd>
          <dt>发布时间</dt><dd>{{ formatDate(item.created_at) }}</dd>
        </dl>
        <p class="desc-box">{{ item.description || '（发布者没有填写详细描述）' }}</p>

        <div v-if="isOwner" class="owner-actions">
          <RouterLink v-if="item.status === 'published'" :to="`/edit/${item.id}`" class="btn btn-ghost btn-sm">编辑启事</RouterLink>
          <button v-if="item.status === 'published'" class="btn btn-ghost btn-sm" @click="doClose">下架</button>
          <button v-if="item.status === 'closed'" class="btn btn-primary btn-sm" @click="doReopen">重新上架</button>
          <button v-if="item.status === 'published' || item.status === 'closed'" class="btn btn-danger btn-sm" @click="doDelete">删除</button>
        </div>
      </div>

      <div class="panel">
        <h2>线索留言 <small>共 {{ clues.length }} 条</small></h2>
        <div v-if="!clues.length" class="empty" style="padding: 20px 0">还没有人提供线索，欢迎补充第一条。</div>
        <div v-for="c in clues" :key="c.id" class="clue-row">
          <div class="claim-head">
            <strong>{{ c.author.nickname }}</strong>
            <span style="font-size: 12px; color: var(--ink-soft)">{{ formatDate(c.created_at) }}</span>
          </div>
          <p class="claim-note">{{ c.content }}</p>
        </div>
        <form v-if="canClue" style="margin-top: 14px" @submit.prevent="submitClue">
          <textarea v-model="clueText" class="input" maxlength="200" placeholder="我好像见过这件物品……（登录后可见）"></textarea>
          <div class="row-actions">
            <button class="btn btn-primary btn-sm" :disabled="!clueText.trim() || busy">发布线索</button>
          </div>
        </form>
        <p v-else-if="!session.user" class="auth-hint">登录后可以给这条启事补充线索。</p>
      </div>
    </div>

    <aside>
      <div class="panel">
        <h2>认领申请 <small v-if="isOwner">共 {{ claims.length }} 条</small></h2>

        <template v-if="isOwner">
          <p v-if="!claims.length" style="font-size: 13px; color: var(--ink-soft)">
            {{ item.status === 'published' ? '还没有人申请认领。' : '暂无认领申请记录。' }}
          </p>
          <div v-for="c in claims" :key="c.id" class="claim-row">
            <div class="claim-head">
              <strong>{{ c.applicant.nickname }}</strong>
              <span class="status" :class="`pill-${c.status}`">{{ claimLabel[c.status] }}</span>
            </div>
            <p class="claim-note">{{ c.note || '（未填写说明）' }}</p>
            <div class="row-actions">
              <button v-if="c.status === 'pending'" class="btn btn-primary btn-sm" :disabled="busy" @click="decide(c.id, 'approve')">通过</button>
              <button v-if="c.status === 'pending'" class="btn btn-ghost btn-sm" :disabled="busy" @click="decide(c.id, 'reject')">驳回</button>
              <button v-if="c.status === 'approved'" class="btn btn-amber btn-sm" :disabled="busy" @click="decide(c.id, 'complete')">确认归还完成</button>
            </div>
          </div>
          <p v-if="item.status === 'claiming'" class="auth-hint">已通过一位申请人的认领，线下交接完成后请点「确认归还完成」。</p>
        </template>

        <template v-else>
          <p v-if="item.status === 'completed'" style="font-size: 14px">这件物品已经完成归还。</p>
          <p v-else-if="item.status === 'closed'" style="font-size: 14px">该启事已下架，不再接受认领申请。</p>
          <template v-else-if="canClaim">
            <form @submit.prevent="submitClaim">
              <div class="field">
                <label>认领说明（证明或找到的经过）</label>
                <textarea v-model="claimNote" class="input" maxlength="200" placeholder="例如：我在东门看台捡到，可当面核对细节"></textarea>
              </div>
              <button class="btn btn-primary" :disabled="busy">提交认领申请</button>
            </form>
          </template>
          <p v-else-if="!session.user" class="auth-hint">登录后可以提交认领申请。</p>
          <p v-else-if="applied" class="auth-hint">你的认领申请已提交，请等待发布者处理。</p>
          <p v-else-if="item.status === 'claiming'" class="auth-hint">已有人通过认领，等待线下交接完成。</p>
          <p v-else class="auth-hint">你是这条启事的发布者，不能认领自己的启事。</p>
        </template>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { session, toast } from '../ui'

const route = useRoute()
const router = useRouter()

const item = ref(null)
const claims = ref([])
const clues = ref([])
const loading = ref(true)
const busy = ref(false)
const claimNote = ref('')
const clueText = ref('')
const applied = ref(false)

const statusLabel = { published: '展示中', claiming: '认领中', completed: '已完成', closed: '已下架' }
const claimLabel = { pending: '待处理', approved: '已通过', rejected: '已驳回', completed: '已归还' }

const isOwner = computed(() => {
  if (!session.user || !item.value) return false
  return session.user.is_admin || session.user.id === item.value.owner.id
})
const canClaim = computed(() => !!session.user && !isOwner.value && item.value?.status === 'published' && !applied.value)
const canClue = computed(() => !!session.user && ['published', 'claiming'].includes(item.value?.status))

function formatDate(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function load() {
  loading.value = true
  try {
    const id = route.params.id
    const [detail, clueRes] = await Promise.all([api.item(id), api.clues(id)])
    item.value = detail
    clues.value = clueRes.clues
    if (session.user && (session.user.is_admin || session.user.id === detail.owner.id)) {
      const claimRes = await api.itemClaims(id)
      claims.value = claimRes.claims
    } else {
      claims.value = []
    }
  } catch (err) {
    item.value = null
    toast(err.message, 'err')
  } finally {
    loading.value = false
  }
}

async function submitClaim() {
  busy.value = true
  try {
    await api.applyClaim(item.value.id, { note: claimNote.value })
    claimNote.value = ''
    applied.value = true
    toast('认领申请已提交，请等待发布者处理', 'ok')
    await load()
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

async function decide(claimId, action) {
  busy.value = true
  try {
    const label = { approve: '已通过该认领申请', reject: '已驳回该认领申请', complete: '已确认归还完成' }[action]
    await api[`${action}Claim`](claimId)
    toast(label, 'ok')
    await load()
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

async function submitClue() {
  busy.value = true
  try {
    await api.addClue(item.value.id, clueText.value.trim())
    clueText.value = ''
    toast('线索已发布', 'ok')
    await load()
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

async function doClose() {
  try {
    await api.closeItem(item.value.id)
    toast('启事已下架', 'ok')
    await load()
  } catch (err) {
    toast(err.message, 'err')
  }
}

async function doReopen() {
  try {
    await api.reopenItem(item.value.id)
    toast('启事已重新上架', 'ok')
    await load()
  } catch (err) {
    toast(err.message, 'err')
  }
}

async function doDelete() {
  if (!window.confirm('确定删除这条启事吗？删除后无法恢复。')) return
  try {
    await api.deleteItem(item.value.id)
    toast('启事已删除', 'ok')
    router.push({ name: 'home' })
  } catch (err) {
    toast(err.message, 'err')
  }
}

watch(() => route.params.id, () => { load() })
onMounted(load)
</script>
