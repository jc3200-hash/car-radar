# backend — FastAPI 服务

## 目录
```
backend/
├── requirements.txt
├── data/                    # 运行时生成（已 gitignore）：SQLite 文件、Chroma 向量库
└── app/
    ├── main.py              # FastAPI 入口、CORS、启动时建表
    ├── config.py            # 配置
    ├── schemas.py           # 请求/响应数据结构（前后端契约）
    ├── catalog.py           # 支持的车型目录：make + model + year → 底盘代号
    ├── llm.py               # Claude 客户端封装（没有 Key 时各模块自动降级）
    ├── db.py                # SQLite 连接与建表
    ├── api/routes.py        # REST 路由
    ├── agent/               # 调度层：串起四个模块
    ├── scraper/             # 1. 数据采集（目前返回模拟成交记录）
    ├── knowledge/           # 2. 通病知识库（Chroma + 检索比对 + LLM 总结）
    ├── condition/           # 3. 车况判定（Claude / 本地规则）
    ├── pricing/             # 4. 价格比较（统计）
    └── mock/data.py         # 模拟成交记录、示例卖家描述
```

## Claude API Key（可选）
不配置也能完整运行：车况判定和通病总结会改用本地规则 / 模板，页面上会标注"本地规则"。
配置后改用 Claude（默认 `claude-opus-5`，可用环境变量 `CAR_RADAR_MODEL` 覆盖）：
```bash
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```
在同一个终端里再启动 uvicorn。`/api/health` 返回的 `llm` 字段显示是否启用。

## API
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查，`llm` 表示是否启用 Claude |
| GET | `/api/vehicles` | 支持的 make / model / 年份（前端下拉框） |
| GET | `/api/sample-description` | 示例卖家描述（虚构，用于演示） |
| POST | `/api/pricing` | ① 价格分析：成交统计、分组表、个例、明细 |
| POST | `/api/condition` | ② 车况风险：风险点、加分项、追问建议 |
| POST | `/api/known-issues` | ③ 已知通病：知识库检索 + 与卖家描述比对 |
| POST | `/api/analyze` | 单台车一次性分析（挂牌链接入口，等数据采集做完后使用） |

`/api/condition` 请求示例：
```json
{ "make": "Mercedes-Benz", "model": "E350", "year": 2007, "mileage": 86000, "description": "..." }
```
`/api/known-issues` 同上，`description` 可选。

`/api/pricing` 请求示例（`mileage`、`price` 可选）：
```json
{ "make": "Mercedes-Benz", "model": "E350", "year": 2009, "mileage": 85000, "price": 13500 }
```
不支持的车型返回 400。

启动后可在 http://localhost:8000/docs 查看交互式文档。
