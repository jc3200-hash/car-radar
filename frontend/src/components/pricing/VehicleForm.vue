<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  vehicles: { type: Array, required: true }, // [{ make, model, chassis, years }]
  loading: Boolean,
})
const emit = defineEmits(['submit'])

const make = ref('')
const model = ref('')
const year = ref(null)
const mileage = ref(null)
const price = ref(null)

const makes = computed(() => [...new Set(props.vehicles.map((v) => v.make))])
const models = computed(() => props.vehicles.filter((v) => v.make === make.value))
const selected = computed(() => models.value.find((v) => v.model === model.value))
const years = computed(() => [...(selected.value?.years ?? [])].sort((a, b) => b - a))

// 级联：上一级变了，下一级自动落到第一个可选项
watch(makes, (list) => { if (!list.includes(make.value)) make.value = list[0] ?? '' }, { immediate: true })
watch(models, (list) => { if (!list.some((v) => v.model === model.value)) model.value = list[0]?.model ?? '' }, { immediate: true })
watch(years, (list) => { if (!list.includes(year.value)) year.value = list[0] ?? null }, { immediate: true })

const canSubmit = computed(() => make.value && model.value && year.value && !props.loading)

function submit() {
  if (!canSubmit.value) return
  emit('submit', {
    make: make.value,
    model: model.value,
    year: year.value,
    mileage: mileage.value || undefined,
    price: price.value || undefined,
  })
}
</script>

<template>
  <form class="card form" @submit.prevent="submit">
    <div class="fields">
      <label>
        <span>Make 品牌</span>
        <select v-model="make">
          <option v-for="m in makes" :key="m" :value="m">{{ m }}</option>
        </select>
      </label>
      <label>
        <span>Model 车型</span>
        <select v-model="model">
          <option v-for="v in models" :key="v.model" :value="v.model">{{ v.model }}</option>
        </select>
      </label>
      <label>
        <span>Year 年份</span>
        <select v-model.number="year">
          <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        </select>
      </label>
      <label>
        <span>Mileage 里程 <em>可选</em></span>
        <input v-model.number="mileage" type="number" min="0" step="1000" placeholder="例如 85000" />
      </label>
      <label>
        <span>Price 你看到的价格 <em>可选</em></span>
        <input v-model.number="price" type="number" min="0" step="100" placeholder="USD" />
      </label>
      <button type="submit" class="primary" :disabled="!canSubmit">
        {{ loading ? '抓取并统计中…' : '查看价格统计' }}
      </button>
    </div>

    <p v-if="selected" class="resolved">
      已识别车型：<strong>{{ year }} {{ make }} {{ model }}</strong>
      <span class="chip">{{ selected.chassis }}</span>
    </p>
    <p class="muted hint">目前仅支持美国市场车型；更多车型陆续加入。</p>
  </form>
</template>

<style scoped>
.fields {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr));
  gap: 12px;
  align-items: end;
}
label { display: flex; flex-direction: column; gap: 4px; font-size: 13px; color: var(--muted); }
label em { font-style: normal; font-size: 11px; color: var(--muted); opacity: 0.8; margin-left: 4px; }
select, input {
  font: inherit; color: var(--text); background: var(--card);
  padding: 8px 10px; border: 1px solid var(--border); border-radius: 6px; min-width: 0;
}
.resolved { margin: 14px 0 0; font-size: 14px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.chip {
  font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px;
  background: var(--accent-soft); color: var(--accent);
}
.hint { margin: 4px 0 0; }
</style>
