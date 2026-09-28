import mockVehicles from '../mock/vehicles.json'
import mockPricing from '../mock/pricing.json'
import mockCondition from '../mock/condition.json'
import mockIssues from '../mock/known_issues.json'
import mockSample from '../mock/sample_description.json'

// 默认请求后端；在 .env.local 里设置 VITE_USE_MOCK=true 可以不启动后端、只看固定示例
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

const BACKEND_DOWN = '连不上后端，请确认已启动 uvicorn（端口 8000）'

async function request(path, body) {
  let res
  try {
    res = await fetch(path, body === undefined ? {} : {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error(BACKEND_DOWN)
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    // 后端没启动时，Vite 代理返回的是非 JSON 的 5xx
    if (data === null && res.status >= 500) throw new Error(BACKEND_DOWN)
    const detail = Array.isArray(data?.detail) ? data.detail.map((d) => d.msg).join('；') : data?.detail
    throw new Error(detail || `请求失败：${res.status}`)
  }
  return data
}

async function mock(data) {
  await delay(300)
  return structuredClone(data)
}

/** 支持的车型目录：[{ make, model, chassis, years }] */
export function getVehicles() {
  return USE_MOCK ? mock(mockVehicles) : request('/api/vehicles')
}

/** ① 价格分析，结构见 backend/app/schemas.py 的 PricingReport */
export function getPricingReport({ make, model, year, mileage, price }) {
  return USE_MOCK ? mock(mockPricing) : request('/api/pricing', { make, model, year, mileage, price })
}

/** ② 车况风险，结构见 ConditionReport */
export function getConditionReport({ make, model, year, mileage }, description) {
  return USE_MOCK ? mock(mockCondition) : request('/api/condition', { make, model, year, mileage, description })
}

/** ③ 已知通病，结构见 KnownIssuesReport；description 可为空 */
export function getKnownIssues({ make, model, year }, description) {
  return USE_MOCK
    ? mock(mockIssues)
    : request('/api/known-issues', { make, model, year, description: description || undefined })
}

/** 示例卖家描述（虚构），用于演示 ② ③ */
export async function getSampleDescription() {
  const data = USE_MOCK ? mockSample : await request('/api/sample-description')
  return data.description
}
