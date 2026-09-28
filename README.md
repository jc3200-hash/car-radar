# car-radar

美国二手老车咨询工具：选定一台车，给出 **① 价格分析**、**② 车况风险**、**③ 该年份已知通病**。

> 第一版目标车型：Mercedes-Benz W211 E350（2006–2009）。
>
> | 模块 | 状态 |
> |---|---|
> | pricing 价格统计 | ✅ 已实现（统计逻辑真实） |
> | condition 车况判定 | ✅ 已实现（Claude；无 Key 时用本地规则） |
> | knowledge 通病知识库 | ✅ 已实现（Chroma 向量检索 + 比对 + 总结） |
> | scraper 数据采集 | ⏳ 未实现，成交记录目前是模拟数据 |

## 架构

```
             Vue 3 前端 (5173)
                   │  REST: /api/pricing  /api/condition  /api/known-issues
                   ▼
            FastAPI 后端 (8000)
                   │
            agent（调度层）
     ┌─────────┬───┴──────┬──────────┐
     ▼         ▼          ▼          ▼
  scraper   knowledge  condition   pricing
  数据采集   通病知识库   车况判定    价格比较
  BaT/C&B   RAG+向量库   LLM读描述   纯统计
     │                                ▲
     └──────► SQLite (成交记录) ───────┘
```

各模块说明见各自目录下的 README：
[agent](backend/app/agent/README.md) ·
[scraper](backend/app/scraper/README.md) ·
[knowledge](backend/app/knowledge/README.md) ·
[condition](backend/app/condition/README.md) ·
[pricing](backend/app/pricing/README.md) ·
[backend](backend/README.md) ·
[frontend](frontend/README.md)

## 目录结构

```
car-radar/
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── data/                 # SQLite
│   └── app/
│       ├── main.py  config.py  schemas.py  catalog.py  llm.py  db.py
│       ├── api/  agent/  scraper/  knowledge/  condition/  pricing/
│       └── mock/
└── frontend/
    ├── package.json  vite.config.js  index.html
    └── src/
        ├── App.vue  store.js  api/  mock/  utils/
        ├── views/        # 三个面板：Pricing / Condition / KnownIssues
        └── components/
```

## 本地启动

需要 Python 3.10+、Node.js 18+。

### 1. 后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- 健康检查：http://localhost:8000/api/health
- API 文档：http://localhost:8000/docs
- 首次查询通病时会自动下载向量模型（约 80MB），之后走本地缓存
- 想用 Claude 分析车况：见 [backend/README.md](backend/README.md) 的「Claude API Key」，不配也能用

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 。前端默认请求后端，**两边都要启动**。

Windows 上如果 PowerShell 提示"禁止运行脚本"，把 `npm` 换成 `npm.cmd`。

只想看页面、不启动后端：把 `frontend/.env.example` 复制为 `frontend/.env.local`，
设置 `VITE_USE_MOCK=true`，重启 `npm run dev`（显示固定示例，不随输入变化）。

## 下一步
1. scraper：抓取 BaT / C&B 的 W211 E350 成交记录入库，替换模拟数据
2. 挂牌链接入口：抓取卖家描述，自动填入车况 / 通病面板
3. condition：图片分析
