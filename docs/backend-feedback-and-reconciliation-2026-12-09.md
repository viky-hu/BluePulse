# 12 月 9 日补测对账与后端交接

核验日期：北京时间 2026-12-09（截至 19:55）。分支：`main`。本次仅在本机更换模型配置至 AutoDL、使用现有补抓/重跑入口执行 12 月 1 日至 12 月 9 日空窗期补测并对账，**未修改后端源码、采集规则、业务门槛或发布策略**。

补测前已生成并通过完整性校验的本机备份：`backend/data/backups/bluepulse-20261209T114237963391Z.sqlite3`；本轮原始取证与重放库保留在本机 Git 忽略目录 `backend/data/collection-audit-2026-12-09/`。

---

## 一、AutoDL 切换与实测结论

- `backend/.env` 已切回 AutoDL 官方入口 `https://www.autodl.art/api/v1`、`llm_id=DeepSeek-V4.1-Flash-1017`（自动命中 `live_model.py` 内置 `autodl_profile`：`thinking={"type":"disabled"}`、`response_format={"type":"json_object"}`、`stream=false`）。
- `Pulse.bat --probe-model` 返回 `配置=valid`、`提供方 /models=listed`，API / Web / Worker 均 `ready`。
- 当日正式 Worker 共向 `www.autodl.art` 发出 **29 次真实生成请求**（`prefilter` ×11、`structure` ×3、`score:1` ×3、`score:2` ×3、`understand` ×3、`translate` ×6）：**29/29 HTTP 200、0 传输/接口报错、`reasoning_tokens=0`**。
- 新稿 Europol《欧盟启用EPRIS跨境警务记录检索系统》（`1539d01e-0a07-442c-b7cd-5f6223155d0e`）经 AutoDL 自动完成采集、正文提取、预筛 `PASS`、结构化（`law`）、双评分（60 分，`qualified`）、写作、归组、767 字中文全文翻译与自动入选精选，FastAPI 与 Next 同源代理均返回 HTTP 200。

---

## 二、12 月 1 日至 12 月 9 日 16 源逐源对账

核查窗口：北京时间 **2026-12-01 00:00 至 2026-12-09 19:55**。数据库 `source_runs` 显示停机空窗为 **12-05 22:16 至 12-09 10:25**（12-06 至 12-08 连续三天零运行）。

独立取证采用两路交叉核验：
1. `collection_recovery replay`（以 12-01 20:58 备份 `bluepulse-20261201T125842273412Z.sqlite3` 为基线重放全部 16 源）：16/16 `completed`、0 报错（15 个 `complete`，仅 `spf-police-life` 为 `partial`；`police-science` 本次本机直连成功，返回 13 条）。
2. `source_audit_capture` 独立抓取官方列表/RSS/API **35/36**（仅 `spf-police-life` 归档 API `robots_disallowed`），并抓取 GOV.UK 内容 API 与 SPF Police Life 12 月详情页 **43/43** 核实首发日期与附件类型。

下表仅统计窗口内原站首发、属于已配置频道的唯一规范 URL：

| 信源 | 原站核实 | 补前已在库 | 本次补入 | 已完成当前评审 | 公开／精选 | 覆盖与边界说明 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| GOV.UK Home Office | 19 | 19 | 0 | 19（16 `BLOCK` / 3 `UNKNOWN`） | 0／0 | 另见 5 条统计预告（1 条 12-01 已取消、4 条未来发布日已延期）；3 篇 `UNKNOWN` 均为纯 PDF 附件无 HTML/CSV 正文 |
| Europol Newsroom | 8 | 8 | 0 | 8（1 `PASS` / 7 `BLOCK`） | 1／1 | 12-09 EPRIS 稿自动 `PASS`、60 分精选并完成中文全文翻译 |
| 江苏省公安厅警务动态 | 5 | 5 | 0 | 5（5 `BLOCK`） | 0／0 | 12-01 2 篇、12-04 3 篇 |
| Biometric Update 执法栏目 | 4 | 4 | 0 | 2（2 `BLOCK`）＋**2 篇卡校验** | 1／0 | 12-01 01:36 苏格兰监管稿（原人工公开）本次经 AutoDL 完成 1,754 字全文翻译；12-04 两篇见下文缺陷 1 |
| SPF Police Life | 4 | 2 | **2** | 4（4 `BLOCK`） | 0／0 | 本次经 `source_audit` + `collection_recovery queue --apply` 补入 12-04 *Volunteers in Blue* 与 12-08 *The Human Side of Policing*，补后 `backfill_candidates=0`；全量归档 API 仍 `robots_disallowed` |
| NIST Information Technology | 3 | 3 | 0 | 3（3 `BLOCK`） | 0／0 | 12-02 1 篇、12-08 2 篇 |
| NPCC News | 2 | 2 | 0 | 2（2 `BLOCK`） | 0／0 | 12-01、12-08 各 1 篇 |
| Police Digital Service | 2 | 2 | 0 | 2（2 `BLOCK`） | 0／0 | 仅计入已配置 `/welcome/blog/` 2 篇（12-04）；WP REST 另见 3 条 12-07/08 招聘帖（分类 `848`），属频道外 |
| 苏州市公安局警务动态 | 2 | 2 | 0 | 2（2 `BLOCK`） | 0／0 | 12-03、12-09 各 1 篇 |
| 南京市公安局警务动态 | 1 | 1 | 0 | 1（1 `BLOCK`） | 0／0 | 12-07 1 篇 |
| HTX News | 0 | 0 | 0 | 0 | 0／0 | 真实零发稿（最新 11-30） |
| Police Science & Technology | 0 | 0 | 0 | 0 | 0／0 | 本次直连成功，真实零发稿（最新 11-05） |
| NIST Public Safety | 0 | 0 | 0 | 0 | 0／0 | 真实零发稿（最新 11-18） |
| NIST Forensic Science | 0 | 0 | 0 | 0 | 0／0 | 真实零发稿（最新 10-08） |
| NIST Standards | 0 | 0 | 0 | 0 | 0／0 | 真实零发稿（最新 11-24） |
| StateScoop 执法科技 | 0 | 0 | 0 | 0 | 0／0 | 真实零发稿（最新 10-15） |
| **合计（16 源）** | **50** | **48** | **2** | **48／50（2 篇卡校验）** | **2／1** | `ccgp-policing-tech` 保持停用 |

---

## 三、需后端队友解决的问题清单

### 1. 【高优】`editorial_copy.py` 数值换算仅覆盖人民币，误杀 2 篇 12 月高价值警务科技外文稿

- **现象与原文**：以下 2 篇 Biometric Update 稿件此前在 ModelScope 上因 `provider_output_truncated` 失败；12-09 切到 AutoDL 重跑后，均已完整通过 `prefilter=PASS`、`structure`、`score:1`、`score:2` 和 `understand`（全部 HTTP 200、`reasoning_tokens=0`），但在最后文案校验抛出 `ValueError("invalid_editorial_copy")` 导致整篇 `analyze` 失败、无法公开，同时阻塞了 `2026-12-04` 与 `2026-12-05` 两期刊期（`pendingReports=1`）：
  1. `9c423ac2-4b13-49a7-a630-c56c0319ca84`（2026-12-03 18:53 UTC / 12-04 02:53 北京时间）：[Bedroq wins £263K contract for Met Police fixed facial recognition cameras](https://www.biometricupdate.com/202612/bedroq-wins-263k-contract-for-met-police-fixed-facial-recognition-cameras)
     - AutoDL 预筛 `PASS`（`direct`），分类 `law`，双评分 **67 / 60（均分 63）**。
     - 原文数值 `£263,000`（`£263K`），模型正常译为 `26.3万英镑`；`title_copy` 与 `summary_copy` 均因 `26.3` 不在 `_numbers(original)` 中而失败。
  2. `f67afe48-7fed-4612-aa81-9ee9ae1c09e4`（2026-12-04 11:46 UTC / 12-04 19:46 北京时间）：[Interpol’s Biometric Hub reports more than 6,000 biometric matches](https://www.biometricupdate.com/202612/interpols-biometric-hub-reports-more-than-6000-biometric-matches)
     - AutoDL 预筛 `PASS`（`direct`），分类 `practice`，双评分 **60 / 60（均分 60）**。
     - 原文数值 `over 500,000 fingerprint and facial recognition searches`，模型正常译为 `逾50万次指纹和人脸识别检索`；`summary_copy` 因 `50` 不在 `_numbers(original)` 中而失败。
- **源码定位**：`backend/bluepulse_backend/editorial_copy.py` 第 75–78 行（`_YUAN`）及第 150–156 行（`_validate_facts`）。目前仅对人民币/元金额展开 `万/亿` 倍率，未覆盖外币（英镑/美元/欧元等）与通用中文数量级（`万次`、`万人`、`亿` 等）及英文 `K/M/B` 缩写。
- **验收条件**：
  - 扩展 `_validate_facts` 数值等价核对，支持非人民币货币及普通计数的中文 `万/亿`（如 `26.3万英镑` ↔ `£263,000`/`£263K`、`50万次` ↔ `500,000`），同时仍拒绝无原文依据的虚构数字。
  - 使用上述两篇原文及已保存的 AutoDL `understand` 输出作为回归用例通过校验，重跑两篇后正常写入 `editorial_revision` 并进入公开列表。

### 2. 【高优】补齐前端已切换的 AI 周报 / 月报后端生成与读取接口

- **现状**：前端已于 2026-12-02（提交 `05098a8`，说明见 [前端日报与热点榜调整说明](pulse-daily-removal-2026-12-02.md)）移除日报与热点榜视图，菜单与页面已切换为 `/weekly`、`/weekly/:key`、`/monthly`、`/monthly/:key`。
- **实机验证**：后端 `backend/bluepulse_backend/edition_routes.py` 目前仅有 `/api/v1/site/reports/daily/*`；实测 `GET /api/v1/site/reports/weekly/latest-page` 与前端代理 `GET /api/bluepulse/site/reports/weekly/latest-page` 均返回 **HTTP 404**，且后端无周报/月报的定时任务、数据表或手动触发 CLI。
- **前端契约与验收条件**：
  - 前端已对接的同源代理上游接口为：
    - `GET /api/v1/site/reports/{weekly|monthly}/latest-page`
    - `GET /api/v1/site/reports/{weekly|monthly}/{key}`
    - `GET /api/v1/site/reports/{weekly|monthly}/navigation/{key}`
  - 具体 DTO 字段、刊期 key 格式与严格校验规则见 `src/app/_reports/_types.ts`、`src/app/_reports/_data.ts` 与 `src/app/_reports/_route.ts`。
  - 需实现周报/月报的持久化编排、Worker 定时触发、手动触发/补刊 CLI 命令（类似 `daily-range`）及上述只读接口，在真实业务库验证 `latest-page`、指定期号、导航及空刊/未发布状态。

### 3. 【中优】`editorial_copy.py` `_stage_qualified` 漏判“未声称已部署”否定前缀

- **现象**：在 AutoDL 上运行 `python -m bluepulse_backend.model_smoke_check`（回执：`backend/data/model-api-check/autodl-20261209-01/report.json`）时，AutoDL 正常返回 HTTP 200 与合法 JSON，将虚构测试稿中的 *"No operational deployment or measured improvement is claimed"* 准确译作“**未声称已部署**或取得可测量的改进”。
- **源码定位**：`backend/bluepulse_backend/editorial_copy.py` 第 67 行（`_DEPLOYED`）与第 171–175 行（`_stage_qualified`）。`_stage_qualified` 仅匹配 `prefix.endswith(("未", "将"))` 或固定词组，未覆盖 `未声称`、`未表明`、`未提及` 等“否定词 + 动词 + 已部署”结构，导致合法否定表述被误判为夸大部署状态并抛出 `invalid_editorial_copy`（被 `LiveAnalyzer.analyze` 包装为 `provider_invalid_schema`）。
- **验收条件**：补充该类否定前缀识别（如 `未(?:声称|表明|说明|提及|证实|确认)`），新增单元测试覆盖，并重新跑通 `model_smoke_check` 3 次调用闭环。

### 4. 【复核项】编辑拒收抽查与既有交接跟进

- **建议复核的 12 月拒收样本**：[Clearview AI contracts span police agencies in Colombia and the US](https://www.biometricupdate.com/202612/clearview-ai-contracts-span-police-agencies-in-colombia-and-the-us)（12-08 05:32 北京时间，当前 `BLOCK`，模型理由认为以合同金额与采购争议为主、未展开技术实现）；因窗口内公开量偏少，请结合警务生物识别治理口径复核。
- **窗口前历史截断积压**：12 月 1 日之前发布的 6 篇南京/苏州稿（5–10 月，12-01 首采）与 4 篇 NIST IT 修订稿（6–8 月）在 ModelScope 阶段因 `provider_output_truncated` 失败未留当前研判；待上述 `editorial_copy.py` 修复后可决定是否批量补跑。
- **延续中的前期后端交接**：请同时结合 [12-03 精选规则与链路核验](featured-pipeline-audit-2026-12-03.md)（南京/苏州默认门槛为空、`test_pipeline_worker.py` 与 v9 提示词失配）、[12-01 补抓与后端交接](backend-feedback-collection-recovery-2026-12-01.md)（空库启动缺注册南京/苏州、SPF Police Life 归档与标题过滤、GOV.UK 已取消统计预告、人工改判补双评分）以及 12-03 媒体扩源调研（[候选清单](media-source-discovery-2026-12-03.md)、[采集可行性评估](media-crawler-feasibility-2026-12-03.md)）一并推进。
