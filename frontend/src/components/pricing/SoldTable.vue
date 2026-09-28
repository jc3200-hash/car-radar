<script setup>
import { computed, ref } from 'vue'
import { usd, miles, SOURCE_LABEL } from '../../utils/format.js'

const props = defineProps({ records: { type: Array, required: true } }) // SoldRecord[]
const emit = defineEmits(['consult'])

const COLUMNS = [
  { key: 'sold_date', label: '成交日期' },
  { key: 'title', label: '车辆' },
  { key: 'mileage', label: '里程', num: true },
  { key: 'sold_price', label: '成交价', num: true },
  { key: 'source', label: '来源' },
]
const sortKey = ref('sold_date')
const sortDesc = ref(true)

function sortBy(key) {
  if (sortKey.value === key) sortDesc.value = !sortDesc.value
  else { sortKey.value = key; sortDesc.value = key !== 'mileage' }
}

const sorted = computed(() => {
  const k = sortKey.value
  const dir = sortDesc.value ? -1 : 1
  return [...props.records].sort((a, b) => (a[k] > b[k] ? dir : a[k] < b[k] ? -dir : 0))
})
</script>

<template>
  <section class="card">
    <h2>全部成交记录（{{ records.length }}）</h2>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th v-for="c in COLUMNS" :key="c.key" :class="{ num: c.num }">
              <button type="button" @click="sortBy(c.key)">
                {{ c.label }}<span v-if="sortKey === c.key">{{ sortDesc ? ' ↓' : ' ↑' }}</span>
              </button>
            </th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in sorted" :key="r.id">
            <td class="muted">{{ r.sold_date }}</td>
            <td>
              <a v-if="r.url" :href="r.url" target="_blank" rel="noopener">{{ r.title }}</a>
              <template v-else>{{ r.title }}</template>
            </td>
            <td class="num">{{ miles(r.mileage) }}</td>
            <td class="num strong">{{ usd(r.sold_price) }}</td>
            <td class="muted">{{ SOURCE_LABEL[r.source] ?? r.source }}</td>
            <td class="num"><button type="button" class="link" @click="emit('consult', r)">咨询</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; min-width: 620px; }
th { text-align: left; padding: 0 8px 6px; }
th button {
  font: inherit; font-size: 12px; font-weight: 600; color: var(--muted);
  background: none; border: none; padding: 0; cursor: pointer;
}
td { padding: 8px; border-top: 1px solid var(--border); white-space: nowrap; }
.num { text-align: right; }
.strong { font-weight: 600; }
a { color: var(--text); }
.link { font: inherit; font-size: 13px; color: var(--accent); background: none; border: none; cursor: pointer; padding: 0; }
</style>
