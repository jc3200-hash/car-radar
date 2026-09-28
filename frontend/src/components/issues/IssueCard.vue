<script setup>
defineProps({ issue: { type: Object, required: true } }) // KnownIssue

const SEVERITY = { high: '高风险', medium: '中风险', low: '低风险' }
const STATUS = {
  addressed: { text: '✓ 卖家提到已处理', cls: 'good' },
  mentioned: { text: '! 描述中有相关迹象', cls: 'warn' },
  unknown: { text: '? 描述未提及', cls: 'unknown' },
}
</script>

<template>
  <article class="issue">
    <header>
      <h3>{{ issue.title }}</h3>
      <span class="tag" :class="issue.severity">{{ SEVERITY[issue.severity] }}</span>
    </header>
    <p class="muted meta">
      {{ issue.component }} · 影响年份 {{ issue.years_affected }}
      <template v-if="issue.typical_repair_cost"> · {{ issue.typical_repair_cost }}</template>
    </p>

    <p class="status" :class="STATUS[issue.status].cls">{{ STATUS[issue.status].text }}</p>
    <blockquote v-if="issue.evidence">“{{ issue.evidence }}”</blockquote>

    <p class="desc">{{ issue.description }}</p>

    <details>
      <summary>症状与检查方法</summary>
      <div class="lists">
        <div>
          <h4>常见症状</h4>
          <ul><li v-for="s in issue.symptoms" :key="s">{{ s }}</li></ul>
        </div>
        <div>
          <h4>买车时怎么查</h4>
          <ul><li v-for="t in issue.check_tips" :key="t">{{ t }}</li></ul>
        </div>
      </div>
    </details>
  </article>
</template>

<style scoped>
.issue { border: 1px solid var(--border); border-radius: 8px; padding: 14px 16px; background: var(--card); }
header { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
h3 { margin: 0; font-size: 15px; }
.meta { margin: 2px 0 8px; }
.status { display: inline-block; margin: 0; font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 6px; }
.status.good { background: var(--good-soft); color: var(--good); }
.status.warn { background: var(--warn-soft); color: var(--warn); }
.status.unknown { background: var(--subtle); color: var(--muted); }
blockquote { margin: 6px 0 0; font-size: 13px; font-style: italic; color: var(--muted); }
.desc { font-size: 14px; line-height: 1.6; margin: 10px 0 6px; }
details summary { font-size: 13px; color: var(--accent); cursor: pointer; }
.lists { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 4px 20px; }
h4 { font-size: 12px; color: var(--muted); margin: 10px 0 4px; }
ul { margin: 0; padding-left: 18px; font-size: 13px; line-height: 1.6; }
</style>
