import { reactive } from 'vue'

// 三个面板共享的状态：在 ① 选定的车、点「咨询这台」选中的成交记录、卖家描述
export const store = reactive({
  step: 'pricing', // 'pricing' | 'condition' | 'issues'
  vehicle: null, // { make, model, year, mileage?, price? }
  consulting: null, // SoldRecord，来自价格面板
  description: '', // 卖家描述，② 和 ③ 共用
})

export function selectVehicle(vehicle) {
  store.vehicle = { ...vehicle }
}

export function consultRecord(record) {
  store.consulting = record
  store.vehicle = { ...store.vehicle, year: record.year, mileage: record.mileage }
  // TODO: 数据采集完成后，用 record.url 自动抓取卖家描述填入 store.description
  store.step = 'condition'
}
