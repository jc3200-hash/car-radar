# Car Radar

在本机运行 Python 3 和 curl。macOS 双击 启动.command，或运行 `python3 server.py 8765` 后访问 http://127.0.0.1:8765/ 。直接打开 index.html 也可使用同目录 catalog.js 离线选车。

## 选车和比较

按品牌、年款、型号、细分型号逐级选择，也可以输入 “2002 330Ci”、底盘代号或部分品牌中文别名。候选保存在浏览器，按品牌自动归入独立货架。卡片自动换行，周围的栏杆仅作装饰。网页界面使用英文，保留中文品牌别名搜索。BMW/Lexus 部分型号按后缀拆分，其他品牌沿用原始目录粒度。整车型号和年款来自 [FuelEconomy.gov 美国燃油经济性数据](https://www.fueleconomy.gov/feg/download.shtml)，2026-12-06 读取，覆盖 1984–2027（不同品牌年款范围不同）。前后端都以美国 EPA 目录中的品牌、型号与年款组合作为收录条件。该目录不代表在售库存，也不包含所有选装包。车源可按平台、价格上限、里程上限和变速箱筛选。拍卖出价、零售要价和成交价保留各自标记。

## 平台覆盖

- Bring a Trailer 读取车型目录（无专用目录时尝试品牌页），每次最多核对四条匹配详情。
- Cars & Bids、Carvana、Cars.com 各有独立的公开搜索入口，仅读取同源详情链接并复核年款和型号。静态 HTML 有车辆结构化数据时保留可确认字段。来源要求浏览器验证或动态加载时展示读取状态和平台入口。
- 本地开发环境实测后三站的实时入口均返回 403。Carvana 的 2021 BMW 330i 和 Lexus ES 350 以及部分 Cars & Bids 记录提供来自公开索引的带日期快照。历史价格和挂牌状态均应回原帖复核。
- 每个来源独立缓存。成功结果五分钟有效，失败两分钟后可重试。有过成功结果时，失败会保留带缓存标记的记录。SQLite 默认存放在本目录，可通过 CAR_RADAR_DB 更改位置。此服务仅绑定回环地址。

可选：在启动服务前设置 BRAVE_SEARCH_API_KEY。来源无法读取时，后端使用 Brave Web Search 按车型限定域名发现候选链接，结果单独显示为“待核实”。该模式需要用户自己的合法 API 订阅，默认不发送搜索请求。索引内容不参与估价或库存计数。

重建目录：下载 [vehicles.csv.zip](https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip)，运行 `python3 build_catalog.py /path/to/vehicles.csv.zip` 后重启服务。解析回归测试：`python3 -m unittest test_markets`。
