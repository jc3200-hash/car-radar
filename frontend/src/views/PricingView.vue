<script setup>
import { onMounted, ref } from 'vue'
import { getVehicles, getPricingReport, USE_MOCK } from '../api/client.js'
import VehicleForm from '../components/pricing/VehicleForm.vue'
import PriceSummary from '../components/pricing/PriceSummary.vue'
import GroupTable from '../components/pricing/GroupTable.vue'
import HighlightCases from '../components/pricing/HighlightCases.vue'
import SoldTable from '../components/pricing/SoldTable.vue'
import { SOURCE_LABEL } from '../utils/format.js'
import { selectVehicle, consultRecord } from '../store.js'

const vehicles = ref([])
const report = ref(null)
const loading = ref(false)
const error = ref('')

async function onSubmit(payload) {
  selectVehicle(payload)
  loading.value = true
  error.value = ''
  try {
    report.value = await getPricingReport(payload)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    vehicles.value = await getVehicles()
  } catch (e) {
    error.value = `车型目录加载失败：${e.message}`
  }
})
</script>

<template>
  <div class="stack">
    <VehicleForm :vehicles="vehicles" :loading="loading" @submit="onSubmit" />

    <p v-if="error" class="error">{{ error }}</p>

    <template v-if="report">
      <p class="muted meta">
        {{ report.vehicle.year }} {{ report.vehicle.make }} {{ report.vehicle.model }} · {{ report.vehicle.generation }}
        · 数据来源：{{ report.sources.map((s) => SOURCE_LABEL[s] ?? s).join('、') }}
        <strong v-if="report.is_mock" class="mock">
          成交记录为模拟数据{{ USE_MOCK ? '（前端 mock 固定展示 2009 款示例）' : '' }}
        </strong>
      </p>

      <p v-if="!report.stats" class="card muted">暂无该车型的成交记录。</p>

      <template v-else>
        <PriceSummary :stats="report.stats" :verdict="report.verdict" />

        <div class="two-col">
          <GroupTable title="按年份" label-header="年份" :groups="report.by_year"
                      caption="同一代车型各年份的成交对比" />
          <GroupTable title="按里程" label-header="里程" :groups="report.by_mileage"
                      :caption="`${report.stats.scope_label} 内按里程分组`" />
        </div>

        <HighlightCases :highlights="report.highlights" @consult="consultRecord" />
        <SoldTable :records="report.records" @consult="consultRecord" />
      </template>
    </template>

    <p v-else-if="!loading" class="card muted empty">选择车型后点「查看价格统计」。</p>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
.two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr)); gap: 16px; }
.meta { margin: 0; }
.mock { color: var(--warn); margin-left: 6px; }
.error { color: var(--bad); margin: 0; }
.empty { text-align: center; }
</style>
