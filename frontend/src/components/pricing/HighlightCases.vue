<script setup>
import { usd, miles, SOURCE_LABEL } from '../../utils/format.js'

defineProps({ highlights: { type: Array, required: true } }) // Highlight[]
const emit = defineEmits(['consult'])
</script>

<template>
  <section class="card">
    <h2>你可能想咨询的个例</h2>
    <p class="muted caption">从成交记录中挑出的代表性车辆，点「咨询这台」进一步看车况。</p>

    <div class="grid">
      <article v-for="h in highlights" :key="h.record.id" class="case">
        <div class="reason">{{ h.label }}</div>
        <div class="title">{{ h.record.title }}</div>
        <div class="price">{{ usd(h.record.sold_price) }}</div>
        <div class="meta muted">
          {{ miles(h.record.mileage) }} · {{ h.record.sold_date }} · {{ SOURCE_LABEL[h.record.source] ?? h.record.source }}
        </div>
        <div class="actions">
          <a v-if="h.record.url" :href="h.record.url" target="_blank" rel="noopener">原帖 ↗</a>
          <button type="button" @click="emit('consult', h.record)">咨询这台</button>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
h2 { margin-bottom: 4px; }
.caption { margin: 0 0 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(210px, 100%), 1fr)); gap: 12px; }
.case {
  border: 1px solid var(--border); border-radius: 8px; padding: 12px;
  display: flex; flex-direction: column; gap: 4px;
}
.reason { font-size: 12px; font-weight: 600; color: var(--accent); }
.title { font-size: 14px; font-weight: 600; }
.price { font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
.meta { font-size: 12px; }
.actions { margin-top: auto; padding-top: 8px; display: flex; justify-content: space-between; align-items: center; }
.actions a { font-size: 13px; color: var(--accent); text-decoration: none; }
.actions button {
  margin-left: auto; font: inherit; font-size: 13px; padding: 5px 12px; cursor: pointer;
  border: 1px solid var(--accent); color: var(--accent); background: transparent; border-radius: 6px;
}
.actions button:hover { background: var(--accent-soft); }
</style>
