# condition — 车况判定

## 职责
读卖家描述（英文），提取风险点、加分项，以及描述没覆盖、建议向卖家追问的问题。
前端「② 车况风险」面板的数据来自这里（`POST /api/condition`）。

| category | 关注点 |
|---|---|
| `rust` | 锈蚀、腐蚀、车辆所在地区是否撒盐 |
| `accident` | 事故、产权（clean / salvage / rebuilt）、补漆钣金 |
| `modification` | 改装，特别是影响排放检测的 |
| `maintenance` | 保养记录、关键维修 |
| `other` | 故障灯、漏油、异响、里程存疑、按现状出售 |

severity：`high` / `medium` / `low` / `good`（加分项）

## 两套引擎
| 引擎 | 何时使用 | 文件 |
|---|---|---|
| Claude（`claude-opus-5`，结构化输出） | 配置了 `ANTHROPIC_API_KEY` | `analyzer.py` |
| 本地关键词规则 | 没有 Key，或 LLM 调用失败时自动降级 | `rules.py` |

返回值里的 `engine` / `engine_note` 会告诉前端用的是哪一套。

**防幻觉**：LLM 给出的每条 `evidence` 都会回到原文里核对，找不到原句就删掉引用。

## 规则引擎的做法
- 描述先按句、再按分句切开（"no accidents, though the bumper was refinished" 会拆成两段）
- 同一分句里命中"加分"规则（如 "no rust"）时，不再报同类别的风险，处理常见否定写法
- 某类别完全没提到时，生成追问建议

## TODO
- [ ] 图片分析 `analyze_images`（轮拱、门槛、底盘照片）
- [ ] 规则覆盖面有限，积累真实描述后补充；或用 LLM 输出反过来校准规则
