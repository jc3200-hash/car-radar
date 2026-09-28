# agent — 调度层

## 职责

### 价格面板：`run_pricing(PricingRequest) -> PricingReport`
```
make + model + year  → catalog.resolve() 确定底盘（W211）；不支持则报错
                     → 每个 scraper.fetch_sold_listings()  抓成交记录（目前 mock）
                     → pricing.build_report()            统计 + 分组表 + 个例
```

### 车况面板：`run_condition(ConditionRequest) -> ConditionReport`
确定车型 → `condition.analyze()`（Claude 或本地规则）

### 通病面板：`run_known_issues(KnownIssuesRequest) -> KnownIssuesReport`
确定车型 → `knowledge.query_known_issues()`（按年份过滤 + 与描述比对 + 总结）

### 单台车分析：`analyze(AnalyzeRequest) -> AnalyzeResponse`
接收一次分析请求（挂牌链接 或 手动填写的年份/里程/价格），依次调用四个模块并汇总结果：

```
AnalyzeRequest
   │
   ├─ 有链接 → scraper.fetch_listing(url) → Listing
   │  无链接 → 用手动字段构造 Listing
   │
   ├─ pricing.evaluate(listing)            → PriceAssessment
   ├─ condition.analyze(listing)           → ConditionReport
   └─ knowledge.query_known_issues(...)    → KnownIssuesReport
   │
AnalyzeResponse
```

## 接口
- `CarRadarAgent.analyze(req: AnalyzeRequest) -> AnalyzeResponse`

## TODO
- [ ] 三个子任务并发执行
- [ ] 用 LLM 做跨模块推理（车况风险点 × 已知通病交叉比对，给出总体建议）
- [ ] 某个模块失败时降级返回部分结果，而不是整体 500
