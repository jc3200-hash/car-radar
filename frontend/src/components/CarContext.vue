<script setup>
import { store } from '../store.js'
import { usd, miles } from '../utils/format.js'
</script>

<template>
  <div v-if="store.vehicle" class="card context">
    <div>
      <span class="muted">当前车辆</span>
      <strong>{{ store.vehicle.year }} {{ store.vehicle.make }} {{ store.vehicle.model }}</strong>
      <span v-if="store.vehicle.mileage" class="muted">· {{ miles(store.vehicle.mileage) }}</span>
    </div>
    <div v-if="store.consulting" class="muted">
      来自成交记录：{{ store.consulting.title }} · {{ usd(store.consulting.sold_price) }} · {{ store.consulting.sold_date }}
    </div>
    <button type="button" class="link" @click="store.step = 'pricing'">更换车辆</button>
  </div>

  <div v-else class="card empty">
    <p>请先在「① 价格分析」里选定一台车。</p>
    <button type="button" class="primary" @click="store.step = 'pricing'">去选车</button>
  </div>
</template>

<style scoped>
.context { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 16px; padding: 12px 20px; }
.context strong { margin-left: 8px; }
.link { margin-left: auto; font: inherit; font-size: 13px; color: var(--accent); background: none; border: none; cursor: pointer; padding: 0; }
.empty { text-align: center; }
.empty p { margin: 0 0 12px; }
</style>
