<script setup>
defineProps({
  engine: { type: String, required: true }, // 'llm' | 'rules' | 'none'
  note: { type: String, default: null },
})
const LABEL = { llm: 'Claude 分析', rules: '本地规则', none: '' }
</script>

<template>
  <p v-if="LABEL[engine] || note" class="engine">
    <span v-if="LABEL[engine]" class="badge" :class="engine">{{ LABEL[engine] }}</span>
    <span v-if="note" class="muted">{{ note }}</span>
  </p>
</template>

<style scoped>
.engine { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 0 0 10px; }
.badge { font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; }
.badge.llm { background: var(--accent-soft); color: var(--accent); }
.badge.rules { background: var(--subtle); color: var(--muted); }
</style>
