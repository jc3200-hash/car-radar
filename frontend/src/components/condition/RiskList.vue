<script setup>
import { computed } from 'vue'

const props = defineProps({ points: { type: Array, required: true } }) // RiskPoint[]

const CATEGORY = { rust: '锈蚀', accident: '事故', modification: '改装', maintenance: '保养', other: '其他' }
const SEVERITY = { high: '高', medium: '中', low: '低', good: '加分' }

const risks = computed(() => props.points.filter((p) => p.severity !== 'good'))
const goods = computed(() => props.points.filter((p) => p.severity === 'good'))
</script>

<template>
  <div class="groups">
    <section>
      <h3>风险点（{{ risks.length }}）</h3>
      <p v-if="!risks.length" class="muted">没有识别到风险点。</p>
      <ul>
        <li v-for="(p, i) in risks" :key="'r' + i">
          <div class="line">
            <span class="tag" :class="p.severity">{{ SEVERITY[p.severity] }}</span>
            <span class="cat">{{ CATEGORY[p.category] }}</span>
            <span class="finding">{{ p.finding }}</span>
          </div>
          <blockquote v-if="p.evidence">“{{ p.evidence }}”</blockquote>
        </li>
      </ul>
    </section>

    <section>
      <h3>加分项（{{ goods.length }}）</h3>
      <p v-if="!goods.length" class="muted">没有识别到加分项。</p>
      <ul>
        <li v-for="(p, i) in goods" :key="'g' + i">
          <div class="line">
            <span class="tag good">✓ 加分</span>
            <span class="cat">{{ CATEGORY[p.category] }}</span>
            <span class="finding">{{ p.finding }}</span>
          </div>
          <blockquote v-if="p.evidence">“{{ p.evidence }}”</blockquote>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%), 1fr)); gap: 8px 24px; }
h3 { font-size: 13px; color: var(--muted); margin: 0 0 4px; }
ul { list-style: none; margin: 0; padding: 0; }
li { padding: 10px 0; border-top: 1px solid var(--border); }
.line { display: flex; align-items: baseline; gap: 8px; font-size: 14px; }
.cat { font-size: 12px; color: var(--muted); flex-shrink: 0; }
.finding { flex: 1; }
blockquote { margin: 4px 0 0; font-size: 13px; font-style: italic; color: var(--muted); }
</style>
