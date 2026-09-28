# scraper — 数据采集层

## 职责
从拍卖站点抓取车辆数据，统一转成 `Listing` 结构：
1. **单个挂牌页**：用户粘贴链接时，抓取该车的年份、里程、价格、卖家描述、图片 → 交给 pricing / condition。
2. **已成交记录**：批量抓取某车型的历史成交，写入 SQLite `sold_listings` 表 → 作为 pricing 的统计样本。

第一版只针对 **Mercedes-Benz W211 E350**。

## 文件
| 文件 | 说明 |
|---|---|
| `base.py` | `BaseScraper` 抽象类：`fetch_listing` / `fetch_sold_listings` / `save` |
| `bring_a_trailer.py` | Bring a Trailer 采集器 |
| `cars_and_bids.py` | Cars & Bids 采集器 |
| `registry.py` | 根据 URL 域名选择采集器 |

## 当前状态
`fetch_listing` 返回 mock 数据；`fetch_sold_listings` / `save` 尚未实现。

## TODO
- [ ] 选型：httpx + BeautifulSoup，或 Playwright（页面有 JS 渲染时）
- [ ] 区分 "Sold for" 与 "Bid to"（流拍）
- [ ] 限速、重试、遵守各站 robots.txt 与服务条款
- [ ] 定时增量采集（新成交记录）
- [ ] 不支持的域名返回明确错误
