# Car Radar

本地开发入口 `demo/`。Python 3 + curl 运行 `python3 server.py 18766`，打开 http://127.0.0.1:18766/ 。macOS 可双击 启动.command。浏览器保存候选。

## 产品约定

- 中文交流，英文 UI。仅选美国 EPA 目录收录的年款车型。
- 左栏 Make → Year → Model → Variant，例如 BMW → 2002 → 330 → Ci。
- 车型卡显示年份、完整型号、已核实底盘。按品牌放入货架；装饰栏杆不拦截操作。
- 展开后才显示实际挂牌，字段为 mi、来源、价格含义、AT/MT/CVT/AMT、原帖具体外观色。
- 维修维护入口内容待用户决定。

## 已实现与限制

- EPA 目录 146 品牌、1984–2027，按原始车型粒度提供；不是实时库存。支持别名搜索和车源过滤。
- 四站适配器、SQLite 缓存、同源详情核对。BaT 实测成功，C&B/Carvana/Cars.com HTTP 请求实测 403。
- 历史快照带日期。可选 BRAVE_SEARCH_API_KEY 发现待核实链接，未配置 key 时不运行。
- 新增本地 Browser Use Agent、异步任务、字段原文展示。只在用户点按钮后启动，一个任务最多 18 步/180 秒，外层 240 秒超时。实际模型任务尚未验证，当前机器未配置模型。
- Agent 输出标为 observed，引用是模型报告的原文，尚未独立复核，不能称为 verified。不将它用于机械判断或估价。
- 原仓库 FastAPI/Claude/RAG 尚未与此 demo 集成。

## 本地 Agent

安装 Python 3.11+，在 demo 内创建独立环境并安装固定版本依赖：

```sh
python3.12 -m venv .venv-agent
.venv-agent/bin/pip install -r requirements-agent.txt
```

Chrome 默认使用 macOS 安装位置，可通过 CAR_RADAR_CHROME 更改。运行 server.py 的 shell 配置模型后重启服务：
- 云端兼容接口：CAR_RADAR_AGENT_MODEL 和 OPENAI_API_KEY（或 CAR_RADAR_AGENT_API_KEY）。
- Ollama：CAR_RADAR_AGENT_BASE_URL=http://127.0.0.1:11434/v1 和 CAR_RADAR_AGENT_MODEL=已下载模型名。
- CAR_RADAR_AGENT_PYTHON 可指定独立环境 Python。密钥仅使用环境变量，不提交。
- 展开车型 → Refresh sources → Source availability → Search with local agent。登录/验证码时停止并报告。
- Agent 使用新建本地 Chrome，未接管个人浏览器资料。Browser Use 执行模型生成代码，应仅在可信本地开发环境运行。

测试 `python3 -m unittest discover -p 'test_*.py'`。重建 catalog.js 使用 `python3 build_catalog.py vehicles.csv.zip`。
数据源 https://www.fueleconomy.gov/feg/download.shtml 。Agent https://github.com/browser-use/browser-use 。

下一步：配置模型后实测一个车型；标注挂牌评估漏收/错归/字段误填；再处理用户确认的维修界面。
