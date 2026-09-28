# pricing — 价格比较

## 职责
**不使用 AI**，只基于成交数据做统计，判断一台车价格偏高、合理还是偏低。
前端「① 价格分析」面板的数据全部来自这里。

## 接口
- `PriceEvaluator.build_report(vehicle, listings, sources, mileage=None, price=None) -> PricingReport`
  —— 价格面板（`POST /api/pricing`），**已实现**
- `PriceEvaluator.evaluate(listing) -> PriceAssessment` —— 单台车评估（`/api/analyze`），目前返回 mock

## 算法
1. **统计口径**：同年份成交；少于 `MIN_SAMPLE`(5) 台时放宽到 ±1 年
2. **统计值**：中位数、P25–P75、最低/最高、中位里程、成交时间范围
3. **分组表**：按年份（整代车型）、按里程段（`MILEAGE_BUCKETS`）
4. **结论**（用户填了价格时）：`delta = (价格 - 中位数) / 中位数`，
   `|delta| ≤ FAIR_BAND_PCT`(10%) 为合理；再给出百分位
5. **个例**：里程最接近（或最接近中位数）、最近成交、最低价、最高价、最低里程，同一台车不重复

## 当前状态
统计逻辑是真实的；输入的成交记录来自 scraper 的 mock 数据。

## TODO
- [ ] 从 SQLite 读取成交记录（`find_comparables`），替代每次实时抓取
- [ ] 按里程做价格修正（回归），而不只是分组
- [ ] 成交时间衰减（近期权重更高）
- [ ] 区分 Sedan / Wagon / 4MATIC 等配置
- [ ] `evaluate` 复用 `build_report`
