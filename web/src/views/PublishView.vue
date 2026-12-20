<template>
  <div class="form-card">
    <h1>{{ isEdit ? '编辑启事' : '发布启事' }}</h1>

    <div class="field">
      <label>启事类型</label>
      <div class="type-pick">
        <div class="type-option" :class="{ 'is-on': form.type === 'lost' }" @click="form.type = 'lost'">
          <strong>寻物启事</strong>
          <span>我丢了东西，希望有人提供线索</span>
        </div>
        <div class="type-option" :class="{ 'is-on': form.type === 'found' }" @click="form.type = 'found'">
          <strong>招领启事</strong>
          <span>我捡到了东西，寻找失主</span>
        </div>
      </div>
    </div>

    <div class="field">
      <label>标题</label>
      <input v-model="form.title" class="input" maxlength="60" placeholder="例如：拾到一张校园一卡通（尾号 3721）" />
    </div>

    <div class="field">
      <label>分类</label>
      <select v-model="form.category_id" class="input">
        <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
    </div>

    <div class="field">
      <label>地点</label>
      <input v-model="form.location" class="input" maxlength="60" placeholder="例如：图书馆三楼自修区" />
    </div>

    <div class="field">
      <label>发生日期</label>
      <input v-model="form.happened_at" type="date" class="input" />
    </div>

    <div class="field">
      <label>详细描述</label>
      <textarea v-model="form.description" class="input" maxlength="1000" placeholder="描述物品特征、拾到或丢失的经过，以及对认领人的核对要求。"></textarea>
    </div>

    <div style="display: flex; gap: 10px">
      <button class="btn btn-primary" :disabled="busy" @click="submit">{{ isEdit ? '保存修改' : '发布启事' }}</button>
      <button class="btn btn-ghost" :disabled="busy" @click="$router.back()">取消</button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { session, toast } from '../ui'

const route = useRoute()
const router = useRouter()

const categories = ref([])
const busy = ref(false)
const form = reactive({ type: 'found', title: '', category_id: null, location: '', happened_at: '', description: '' })

const isEdit = computed(() => !!route.params.id)

async function loadCategories() {
  const data = await api.categories()
  categories.value = data.categories
  if (!form.category_id && categories.value.length) form.category_id = categories.value[0].id
}

async function loadItem() {
  const detail = await api.item(route.params.id)
  const allowed = session.user && (session.user.is_admin || session.user.id === detail.owner.id)
  if (!allowed) {
    toast('只能编辑自己发布的启事', 'err')
    router.replace({ name: 'home' })
    return
  }
  if (detail.status !== 'published') {
    toast('只有展示中的启事可以修改', 'err')
    router.replace(`/item/${detail.id}`)
    return
  }
  form.type = detail.type
  form.title = detail.title
  form.category_id = detail.category.id
  form.location = detail.location || ''
  form.happened_at = detail.happened_at || ''
  form.description = detail.description || ''
}

async function submit() {
  if (!form.title.trim()) {
    toast('请填写标题', 'err')
    return
  }
  if (!form.category_id) {
    toast('请选择分类', 'err')
    return
  }
  busy.value = true
  try {
    const payload = {
      type: form.type,
      title: form.title.trim(),
      category_id: Number(form.category_id),
      location: (form.location || '').trim(),
      happened_at: form.happened_at || null,
      description: (form.description || '').trim()
    }
    if (isEdit.value) {
      await api.updateItem(route.params.id, payload)
      toast('启事已更新', 'ok')
      router.push(`/item/${route.params.id}`)
    } else {
      const created = await api.createItem(payload)
      toast('启事已发布', 'ok')
      router.push(`/item/${created.id}`)
    }
  } catch (err) {
    toast(err.message, 'err')
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try {
    await loadCategories()
    if (isEdit.value) await loadItem()
  } catch (err) {
    toast(err.message, 'err')
  }
})
</script>
