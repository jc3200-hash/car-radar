# frontend — Vue 3 + Vite

单页应用，三个面板用顶部标签切换，切换时各面板的输入和结果都会保留。

| 面板 | 输入 | 后端接口 |
|---|---|---|
| ① 价格分析 | Make / Model / Year（级联下拉）+ 里程、价格（可选） | `POST /api/pricing` |
| ② 车况风险 | 卖家描述（英文，可一键填入示例） | `POST /api/condition` |
| ③ 已知通病 | 自动使用 ① 的车型和 ② 的描述 | `POST /api/known-issues` |

在 ① 点「咨询这台」会把那条成交记录带到 ②（年份、里程跟着切换）。

## 目录
```
frontend/src/
├── App.vue                      # 页头 + 面板切换
├── store.js                     # 三个面板共享的状态：当前车辆、选中的成交记录、卖家描述
├── style.css                    # 全局颜色变量、卡片、按钮、标签样式
├── api/client.js                # 所有后端请求；也负责 mock 开关
├── utils/format.js              # 金额、里程、来源名称格式化
├── views/
│   ├── PricingView.vue          # ① 价格分析
│   ├── ConditionView.vue        # ② 车况风险
│   └── KnownIssuesView.vue      # ③ 已知通病
├── components/
│   ├── CarContext.vue           # ② ③ 顶部的"当前车辆"条
│   ├── EngineBadge.vue          # 标注结果来自 Claude 还是本地规则
│   ├── pricing/                 # VehicleForm / PriceSummary / GroupTable / HighlightCases / SoldTable
│   ├── condition/RiskList.vue   # 风险点 + 加分项两列
│   └── issues/IssueCard.vue     # 单条通病：状态、原文引用、症状与检查方法
└── mock/                        # 由后端真实输出导出的固定示例（VITE_USE_MOCK=true 时使用）
```

## Mock 开关
- 默认：请求后端（需要先启动 uvicorn）。
- `.env.local` 里设 `VITE_USE_MOCK=true`：不需要后端，但每个面板都显示固定示例，不随输入变化。

## TODO
- [ ] 价格 vs 里程散点图
- [ ] 数据采集完成后：点「咨询这台」自动抓取该车的卖家描述
- [ ] 加载骨架屏
