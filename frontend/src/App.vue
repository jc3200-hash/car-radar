<script setup>
import { store } from './store.js'
import { USE_MOCK } from './api/client.js'
import PricingView from './views/PricingView.vue'
import ConditionView from './views/ConditionView.vue'
import KnownIssuesView from './views/KnownIssuesView.vue'

const STEPS = [
  { key: 'pricing', label: '① 价格分析' },
  { key: 'condition', label: '② 车况风险' },
  { key: 'issues', label: '③ 已知通病' },
]
</script>

<template>
  <main class="page">
    <header>
      <h1>car-radar</h1>
      <p class="muted">
        美国二手老车咨询 · 第一版仅支持 Mercedes-Benz W211 E350
        <strong v-if="USE_MOCK" class="mock">· 前端 mock 模式（固定示例数据）</strong>
      </p>
    </header>

    <nav class="steps">
      <button v-for="s in STEPS" :key="s.key" type="button"
              :class="{ active: store.step === s.key }" @click="store.step = s.key">
        {{ s.label }}
      </button>
    </nav>

    <!-- 用 v-show 保留各面板的输入和结果，来回切换不丢 -->
    <PricingView v-show="store.step === 'pricing'" />
    <ConditionView v-show="store.step === 'condition'" />
    <KnownIssuesView v-show="store.step === 'issues'" />
  </main>
</template>

<style scoped>
.page { max-width: 1100px; margin: 0 auto; padding: 24px 16px 48px; }
header h1 { margin: 0; font-size: 24px; }
header p { margin: 4px 0 16px; }
.mock { color: var(--warn); }
.steps { display: flex; gap: 4px; margin-bottom: 16px; border-bottom: 1px solid var(--border); overflow-x: auto; }
.steps button {
  font: inherit; font-size: 14px; padding: 8px 14px; background: none; border: none; cursor: pointer;
  color: var(--muted); border-bottom: 2px solid transparent; margin-bottom: -1px; white-space: nowrap;
}
.steps button.active { color: var(--text); font-weight: 600; border-bottom-color: var(--accent); }
</style>
