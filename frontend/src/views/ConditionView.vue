<script setup>
import { ref } from 'vue'
import { store } from '../store.js'
import { getConditionReport, getSampleDescription } from '../api/client.js'
import CarContext from '../components/CarContext.vue'
import EngineBadge from '../components/EngineBadge.vue'
import RiskList from '../components/condition/RiskList.vue'

const report = ref(null)
const loading = ref(false)
const error = ref('')

async function analyze() {
  if (!store.vehicle || !store.description.trim()) return
  loading.value = true
  error.value = ''
  try {
    report.value = await getConditionReport(store.vehicle, store.description)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function fillSample() {
  try {
    store.description = await getSampleDescription()
  } catch (e) {
    error.value = e.message
  }
}
</script>

<template>
  <div class="stack">
    <CarContext />

    <template v-if="store.vehicle">
      <form class="card" @submit.prevent="analyze">
        <h2>卖家描述</h2>
        <p class="muted hint">粘贴 Bring a Trailer / Cars &amp; Bids 等挂牌页上的英文描述，越完整越好。</p>
        <textarea v-model="store.description" rows="9"
                  placeholder="This 2009 Mercedes-Benz E350 ... service records ... no accidents ..."></textarea>
        <div class="actions">
          <button type="submit" class="primary" :disabled="loading || !store.description.trim()">
            {{ loading ? '分析中…' : '分析车况' }}
          </button>
          <button type="button" class="secondary" @click="fillSample">填入示例描述</button>
          <button v-if="store.description" type="button" class="link" @click="store.description = ''; report = null">清空</button>
        </div>
      </form>

      <p v-if="error" class="error">{{ error }}</p>

      <section v-if="report" class="card">
        <h2>车况风险</h2>
        <EngineBadge :engine="report.engine" :note="report.engine_note" />
        <p class="summary">{{ report.summary }}</p>

        <RiskList v-if="report.risk_points.length" :points="report.risk_points" />

        <div v-if="report.questions_to_ask.length" class="questions">
          <h3>建议向卖家追问</h3>
          <ul><li v-for="q in report.questions_to_ask" :key="q">{{ q }}</li></ul>
        </div>

        <p class="muted disclaimer">以上只基于卖家的文字描述，不能代替专业购前检查（PPI）。</p>
        <button type="button" class="secondary" @click="store.step = 'issues'">对照该年份已知通病 →</button>
      </section>
    </template>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
h2 { margin-bottom: 4px; }
.hint { margin: 0 0 10px; }
textarea {
  width: 100%; font: inherit; font-size: 14px; line-height: 1.5; color: var(--text); background: var(--card);
  padding: 10px 12px; border: 1px solid var(--border); border-radius: 6px; resize: vertical;
}
.actions { display: flex; align-items: center; gap: 10px; margin-top: 10px; flex-wrap: wrap; }
.summary { font-size: 15px; line-height: 1.6; margin: 0 0 12px; }
.questions { margin-top: 16px; padding: 12px 16px; border-radius: 8px; background: var(--warn-soft); }
.questions h3 { margin: 0 0 6px; font-size: 14px; }
.questions ul { margin: 0; padding-left: 18px; font-size: 14px; line-height: 1.7; }
.disclaimer { margin: 16px 0 12px; }
.error { color: var(--bad); margin: 0; }
</style>
