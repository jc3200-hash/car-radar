<script setup>
import { usd } from '../../utils/format.js'

defineProps({
  title: { type: String, required: true },
  caption: { type: String, default: '' },
  groups: { type: Array, required: true }, // GroupStat[]
  labelHeader: { type: String, default: '分组' },
})
</script>

<template>
  <section class="card">
    <h2>{{ title }}</h2>
    <p v-if="caption" class="muted caption">{{ caption }}</p>
    <table>
      <thead>
        <tr>
          <th>{{ labelHeader }}</th>
          <th class="num">样本</th>
          <th class="num">中位数</th>
          <th class="num">区间</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="g in groups" :key="g.label" :class="{ target: g.is_target, empty: !g.count }">
          <td>
            {{ g.label }}
            <span v-if="g.is_target" class="you">你的选择</span>
          </td>
          <td class="num">{{ g.count }}</td>
          <td class="num strong">{{ usd(g.median) }}</td>
          <td class="num muted">{{ g.count ? `${usd(g.min)} – ${usd(g.max)}` : '—' }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<style scoped>
h2 { margin-bottom: 4px; }
.caption { margin: 0 0 10px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; }
th { text-align: left; font-size: 12px; font-weight: 600; color: var(--muted); padding: 6px 8px; }
td { padding: 8px; border-top: 1px solid var(--border); }
.num { text-align: right; }
.strong { font-weight: 600; }
tr.target td { background: var(--accent-soft); }
tr.empty td { color: var(--muted); }
.you { font-size: 11px; font-weight: 600; color: var(--accent); margin-left: 6px; }
</style>
