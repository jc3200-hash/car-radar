<script setup>
import { computed, ref, watch } from 'vue'
import { store } from '../store.js'
import { getKnownIssues } from '../api/client.js'
import CarContext from '../components/CarContext.vue'
import EngineBadge from '../components/EngineBadge.vue'
import IssueCard from '../components/issues/IssueCard.vue'

const report = ref(null)
const loading = ref(false)
const error = ref('')
let loadedKey = ''

// 车辆年份和描述决定结果；切到这个面板且二者有变化时才重新请求
const key = computed(() => store.vehicle
  ? `${store.vehicle.make}|${store.vehicle.model}|${store.vehicle.year}|${store.description.trim()}`
  : '')

async function load() {
  if (!store.vehicle) return
  loading.value = true
  error.value = ''
  try {
    report.value = await getKnownIssues(store.vehicle, store.description.trim())
    loadedKey = key.value
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch([() => store.step, key], () => {
  if (store.step === 'issues' && key.value && key.value !== loadedKey) load()
}, { immediate: true })

const counts = computed(() => {
  const c = { addressed: 0, mentioned: 0, unknown: 0 }
  for (const i of report.value?.issues ?? []) c[i.status]++
  return c
})
</script>

<template>
  <div class="stack">
    <CarContext />

    <template v-if="store.vehicle">
      <p v-if="error" class="error">{{ error }}</p>
      <p v-if="loading && !report" class="card muted">正在检索知识库…</p>

      <section v-if="report" class="card" :class="{ stale: loading }">
        <h2>{{ report.year }} {{ report.model }}（{{ report.chassis }}）已知通病</h2>
        <EngineBadge :engine="report.engine" :note="report.engine_note" />
        <p class="summary">{{ report.summary }}</p>

        <p v-if="store.description.trim()" class="counts">
          与卖家描述比对：
          <span class="good">已处理 {{ counts.addressed }}</span>
          <span class="warn">有迹象 {{ counts.mentioned }}</span>
          <span class="muted">未提及 {{ counts.unknown }}</span>
        </p>
        <p v-else class="muted">
          在「② 车况风险」里填入卖家描述后，这里会自动比对哪些通病已经处理过。
          <button type="button" class="link" @click="store.step = 'condition'">去填写</button>
        </p>
      </section>

      <div v-if="report" class="issues" :class="{ stale: loading }">
        <IssueCard v-for="issue in report.issues" :key="issue.id" :issue="issue" />
      </div>
    </template>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
h2 { margin-bottom: 6px; }
.summary { font-size: 15px; line-height: 1.6; margin: 0 0 10px; }
.counts { display: flex; gap: 14px; flex-wrap: wrap; font-size: 13px; margin: 0; }
.counts .good { color: var(--good); font-weight: 600; }
.counts .warn { color: var(--warn); font-weight: 600; }
.issues { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(320px, 100%), 1fr)); gap: 12px; align-items: start; }
.stale { opacity: 0.6; }
.link { font: inherit; font-size: 13px; color: var(--accent); background: none; border: none; cursor: pointer; padding: 0; }
.error { color: var(--bad); margin: 0; }
</style>
