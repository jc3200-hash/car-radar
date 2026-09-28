<script setup>
import { computed } from 'vue'
import { usd, miles } from '../../utils/format.js'

const props = defineProps({
  stats: { type: Object, required: true },
  verdict: { type: Object, default: null },
})

const VERDICT = {
  below: { text: '低于市场', cls: 'good', icon: '↓' },
  fair: { text: '价格合理', cls: 'neutral', icon: '≈' },
  above: { text: '高于市场', cls: 'warn', icon: '↑' },
}

// 区间条：左右各留 5% 余量；用户价格超出范围时也要能画出来
const scale = computed(() => {
  const s = props.stats
  let lo = s.min
  let hi = s.max
  if (props.verdict) {
    lo = Math.min(lo, props.verdict.asking_price)
    hi = Math.max(hi, props.verdict.asking_price)
  }
  const pad = (hi - lo) * 0.05 || 500
  return { lo: lo - pad, hi: hi + pad }
})
const pos = (v) => `${((v - scale.value.lo) / (scale.value.hi - scale.value.lo)) * 100}%`
</script>

<template>
  <section class="card">
    <header class="head">
      <h2>成交价格统计</h2>
      <span class="muted">{{ stats.scope_label }} · {{ stats.date_from }} 至 {{ stats.date_to }}</span>
    </header>

    <div class="tiles">
      <div class="tile">
        <div class="label">成交中位数</div>
        <div class="value hero">{{ usd(stats.median) }}</div>
      </div>
      <div class="tile">
        <div class="label">中间 50% 区间</div>
        <div class="value">{{ usd(stats.p25) }} – {{ usd(stats.p75) }}</div>
      </div>
      <div class="tile">
        <div class="label">成交样本</div>
        <div class="value">{{ stats.sample_size }} 台</div>
      </div>
      <div class="tile">
        <div class="label">中位里程</div>
        <div class="value">{{ miles(stats.median_mileage) }}</div>
      </div>
    </div>

    <div class="range" role="img"
         :aria-label="`成交价从 ${usd(stats.min)} 到 ${usd(stats.max)}，中位数 ${usd(stats.median)}`">
      <div class="track"></div>
      <div class="iqr" :style="{ left: pos(stats.p25), width: `calc(${pos(stats.p75)} - ${pos(stats.p25)})` }"
           :title="`中间 50%：${usd(stats.p25)} – ${usd(stats.p75)}`"></div>
      <div class="tick median" :style="{ left: pos(stats.median) }" :title="`中位数 ${usd(stats.median)}`">
        <span class="tick-label">中位数</span>
      </div>
      <div v-if="verdict" class="tick you" :style="{ left: pos(verdict.asking_price) }"
           :title="`你的价格 ${usd(verdict.asking_price)}`">
        <span class="tick-label">你的价格</span>
      </div>
      <span class="end" :style="{ left: pos(stats.min) }">{{ usd(stats.min) }}</span>
      <span class="end" :style="{ left: pos(stats.max) }">{{ usd(stats.max) }}</span>
    </div>

    <div v-if="verdict" class="verdict" :class="VERDICT[verdict.verdict].cls">
      <span class="badge">{{ VERDICT[verdict.verdict].icon }} {{ VERDICT[verdict.verdict].text }}</span>
      <span>
        你的价格 <strong>{{ usd(verdict.asking_price) }}</strong>，
        比中位数{{ verdict.delta_pct >= 0 ? '高' : '低' }} <strong>{{ Math.abs(verdict.delta_pct) }}%</strong>，
        高于 {{ verdict.percentile }}% 的同款成交。
      </span>
    </div>
    <p v-else class="muted note">填写「你看到的价格」可以判断这台车在市场中的位置。</p>
  </section>
</template>

<style scoped>
.head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
.head h2 { margin: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 12px; }
.tile { padding: 10px 12px; border-radius: 8px; background: var(--subtle); }
.label { font-size: 12px; color: var(--muted); }
.value { font-size: 18px; font-weight: 600; font-variant-numeric: tabular-nums; margin-top: 2px; }
.value.hero { font-size: 26px; }

.range { position: relative; height: 64px; margin: 28px 8px 4px; }
.track { position: absolute; top: 22px; left: 0; right: 0; height: 4px; border-radius: 2px; background: var(--border); }
.iqr { position: absolute; top: 16px; height: 16px; border-radius: 4px; background: var(--accent-soft); border: 1px solid var(--accent); }
.tick { position: absolute; top: 8px; width: 2px; height: 32px; transform: translateX(-1px); }
.tick.median { background: var(--accent); }
.tick.you { background: var(--text); }
.tick.you::after {
  content: ''; position: absolute; top: -6px; left: -4px;
  border: 5px solid transparent; border-top-color: var(--text);
}
.tick-label {
  position: absolute; top: -22px; left: 50%; transform: translateX(-50%);
  font-size: 11px; white-space: nowrap; color: var(--muted);
}
.tick.you .tick-label { top: auto; bottom: -20px; color: var(--text); font-weight: 600; }
.end {
  position: absolute; top: 44px; transform: translateX(-50%);
  font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums;
}

.verdict { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 12px; font-size: 14px; }
.badge { font-weight: 700; padding: 2px 10px; border-radius: 999px; }
.good .badge { background: var(--good-soft); color: var(--good); }
.neutral .badge { background: var(--accent-soft); color: var(--accent); }
.warn .badge { background: var(--warn-soft); color: var(--warn); }
.note { margin: 12px 0 0; }
</style>
