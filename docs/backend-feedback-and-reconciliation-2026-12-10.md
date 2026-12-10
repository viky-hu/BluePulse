# 12 月 10 日 `0c218db` 实测验收、17 源补测与后端工程细节交接

核验日期：北京时间 2026-12-10（截至 11:30）。分支：`main`，对应后端提交 `0c218db`（`feat: add IT Home channels and bounded collection trials`）。本次仅在本机合并远端主线、以官方入口重启常驻 Pulse 并完成断网空窗期 16 源补测与新增 IT 之家两频道全盘补测，**未修改任何后端源码、采集规则、业务门槛或发布策略**。

补测前已生成并通过完整性校验的两份本机 SQLite 快照（Git 忽略）：
- 重启前：`backend/data/backups/bluepulse-20261210T012918766823Z.sqlite3`
- 合并 `0c218db` 启动前：`backend/data/backups/bluepulse-20261210T015121831426Z.sqlite3`
- 本轮原站取证与审计清单：`backend/data/collection-audit-2026-12-10/`

---

## 一、`0c218db` 实机验收与 17 源补测摘要

- **服务与配置**：`Pulse.bat` 常驻运行，`api`（`127.0.0.1:8000`）、`worker`、`web`（`127.0.0.1:3000`）全部 `ready`；规则版本 `e2e1ca15...`、入口指纹 `086bffee...` 与目标库指纹一致；`Pulse.bat --probe-model` 返回 AutoDL `DeepSeek-V4.1-Flash-1017` 为 `valid / listed`。
- **已验证正向生效项**：
  1. `ithome-ai-embodied` 自动登记启用并应用 `local-live-ithome-channels-v1`（`T2`、门槛 76、`excerpt_allowed=true`、`full_text_allowed=false`）；64/64 篇正文提取成功、0 详情失败；10:53 常驻定时巡检自动捕入 4 篇 12-10 上午新稿。
  2. `spf-police-life` 移除标题关键词预过滤生效，首轮自动补入 9 篇 7–11 月历史公开首页稿并完成全文提取与初筛（9/9 `BLOCK`）。
  3. 当日正式 Worker 共完成 **78 次 AutoDL `prefilter` 真实调用**，全部 **HTTP 200、`reasoning_tokens=0`、0 供应商错误**；早先 1 条 `09:32:12` 中断产生的 `unknown` 回执已自动释放并重试完成，当前 `unknown / pending` 回执为 **0**。
- **核查窗口与对账结论**：
  - 原 16 源空窗窗口：**北京时间 2026-12-09 19:55 至 2026-12-10 11:30**（上次成功覆盖集中在 12-09 21:32–21:35，夜间断网至 12-10 09:20）。
  - IT 之家（`ithome-ai-embodied`）：经查 `next.ithome.com/robots.txt` 与 `www.ithome.com/robots.txt` 均 `Disallow: /*?*`，官网“加载更多”分页接口禁止访问；robots 允许范围内的全量快照为 `/ai` 34 篇（12-09 08:31–12-10 10:37）＋ `/ei` 30 篇（12-01 15:45–12-09 23:20），共 **64 篇唯一规范 URL**，经首导＋官方补抓＋常驻巡检已 64/64 入库并完成初筛。

| 信源 | 窗口原站核实 | 补前已在库 | 本次补入 | 模型实调与结果 | 公开／精选 | 备注与覆盖边界 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| `ithome-ai-embodied` | 64 | 0 | 64（首导 `/ai` 30 + 官方补抓 `/ei` 30 + 常驻 4） | 64 次 HTTP 200（`64 BLOCK`） | 0／0 | 分页接口 `robots_disallowed`；见下文工程细节 1 |
| `govuk` | 1（另 1 未来统计预告 + 6 旧稿更新） | 0 | 1 新首发（+ 2 旧稿更新） | 3 次 HTTP 200（新首发 1 `UNKNOWN`；旧稿 2 `BLOCK`） | 0／0 | 8/8 经 Content API 核实 `first_published_at`；12-09 23:46 移民归档无 HTML 正文 |
| `nist-information-technology` | 1 | 0 | 1 | 1 次 HTTP 200（`1 BLOCK`） | 0／0 | 12-09 超级智能风险管理框架草案 |
| `spf-police-life` | 0 | 0（12 月 4 篇已在库） | 0 新稿（+ 9 篇 7~11 月旧稿） | 9 次 HTTP 200（`9 BLOCK`） | 0／0 | 全量归档 API 仍 `robots_disallowed` |
| `police-science` | 未确认（访问受限） | 0 | 0 | 0 | 0／0 | Worker 报 `sitemap_returned_html`；`/news/` 与 `/sitemap.xml` 均返回 `One moment, please...` JS 挑战页（12 KB） |
| 其余 12 个启用源（`europol-news`、`jiangsu-police`、`nanjing-police`、`suzhou-police`、`biometric-update-law-enforcement`、`police-digital-service`、`npcc`、`htx-news`、`nist-public-safety`、`nist-forensic-science`、`nist-standards`、`statescoop-law-enforcement-tech`） | 0 | 0 | 0 | 0 | 0／0 | 均经原站列表/RSS/API 交叉核实为真实零发稿，10:53 常驻巡检全 `complete` |
| *`ccgp-policing-tech`* | — | — | — | — | — | 保持停用，未访问 |

---

## 二、本次发现的后端工程细节与优化建议

### 1. 【高优】多入口源 `ithome-ai-embodied` 首导共享 30 条上限，导致具身智能频道 `/ei` 饿死（0/30 入库）

- **现象与复现证据**：
  - `ithome-ai-embodied` 定义了 `ai`（`https://next.ithome.com/ai`，30 张卡片）和 `embodied`（`https://next.ithome.com/ei`，30 张卡片）两个入口。
  - 2026-12-10 09:52 首次采集（`first_import=true`）的 `source_runs.fetch_metrics` 记录为 `found=60, added=30, detail_queued=30`，两个入口均标 `first_import_limit`。
  - 核对入库的 30 篇规范 URL：`ai` 频道 30/30 全部占满配额（2026-12-09 08:31–12-10 08:54），**`embodied` 频道（2026-12-01 15:45–12-09 23:20）首轮实际入库为 0/30**。
- **影响**：
  - 首轮导入结束后，源进入常规 48 小时发现窗口（`STALE_ON_DISCOVERY`），导致低频的具身智能频道 12-01 至 12-07 的历史稿件无法靠后续常规调度补回；本次是通过本机 `source_audit` + `collection_recovery queue --apply` 手动补齐 30 篇 `/ei` 稿件。
- **源码定位**：
  - `backend/bluepulse_backend/worker.py`（`first_import` 共享每源 30 条上限且顺序遍历 `listing_entries`）
  - `backend/bluepulse_backend/ithome_source.py`（`CHANNELS = {"ai": ..., "embodied": ...}`，虽然 `list_candidates()` 做了解耦交错，但 Worker 走的是逐 `entry` 调用 `iter_entry_pages`）
- **建议验收条件**：
  - 多入口源在 `first_import` 时按入口均分/交错配额，或对每个入口独立设置合理的首导上限，避免高频入口吃光共享额度饿死低频入口；补充多入口首导测试覆盖 `ai + embodied` 两频道均有配额落库。

### 2. 【中优】`source_audit_capture.py` 仍仅导入 `SOURCES`，未同步切至 17 源 `SOURCE_REGISTRY`

- **现象与错误**：
  - `0c218db` 已将 `collection_recovery.py` 与 `source_audit.py` 切换为 `from .source_collection import SOURCE_REGISTRY as SOURCES`，但 `source_audit_capture.py` 仍只导入 `SOURCES`。
  - 执行 `python -m bluepulse_backend.source_audit_capture --plan ...` 时，计划中包含 `ithome-ai-embodied`、`nanjing-police` 或 `suzhou-police` 会在 `_official_host` 抛出 `KeyError: 'nanjing-police'`（同理 `ithome-ai-embodied` / `suzhou-police`）。
- **源码定位**：
  - `backend/bluepulse_backend/source_audit_capture.py` 第 16 行（`from .source_collection import SOURCES`）及第 25–58 行（`official_entries` 未包含 IT 之家两频道、南京/苏州入口）。
- **建议验收条件**：
  - 将 `source_audit_capture.py` 切换至 `SOURCE_REGISTRY`，并在 `official_entries` 中补齐 `ithome-ai-embodied`（`https://next.ithome.com/ai`、`https://next.ithome.com/ei`）、`nanjing-police` 与 `suzhou-police` 官方列表入口；单测验证 17 个启用源均可合法通过 `_official_host` 校验。

### 3. 【低优】IT 之家列表 `data-ot`（毫秒）与详情 `pubtime_baidu`（秒）精度差触发 `source_audit` 误报 `stored_date_differs`

- **现象与证据**：
  - 将 30 篇 `/ei` 稿件经官方 `collection_recovery queue --apply` 完整补入并提取全文后，复跑 `python -m bluepulse_backend.source_audit` 验证覆盖闭环时，输出：`{"passed": false, "sources": {"ithome-ai-embodied": {"stored_date_differs": 30}}, "backfill_candidates": 30}`。
  - 根因：频道页卡片 `data-ot` 精确到毫秒（例如 `2026-12-09T15:20:18.770000+00:00`），且个别稿件与详情页 `#pubtime_baidu`（例如 `2026-12-09T15:20:18+00:00`，仅精确到秒）存在毫秒截断或数秒偏差；`source_audit.py` 的 `_disposition` 仅支持 `precision == "minute"`，未做秒级/亚秒级容差归一化，导致已完整入库的稿件反复被列为补抓候选。
- **源码定位**：
  - `backend/bluepulse_backend/ithome_source.py` 第 70 行（列表 `data-ot`）与第 185–186 行（详情 `%Y/%m/%d %H:%M:%S`）
  - `backend/bluepulse_backend/source_audit.py` 第 161–167 行（`cutoff == actual` 精确微秒比对）
- **建议验收条件**：
  - 列表/详情时间在入库或 `source_audit` 比对时统一归零微秒（或在 `source_audit` 中支持 `precision="second"` / 小范围秒差校验），确保已完整入库的 IT 之家稿件复查时稳定返回 `stored`、`backfill_candidates=0`。

### 4. 【低优】`runtime_health.database_snapshot` 在开机高并发写入时偶发只读锁超时

- **现象与证据**：
  - 09:52 开机恢复并发写入 39 篇新稿与 40 次 AutoDL 回执期间，运行 `Pulse.bat --probe-model` 输出 `内容数据库：无法读取现有快照`（`degraded: database_snapshot_unavailable`）；待写入峰值回落后复跑 `Pulse.bat --check-health` 恢复正常读取。
- **源码定位**：
  - `backend/bluepulse_backend/runtime_health.py` 第 222–225 行：`sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)` 后立即执行 `db.execute('BEGIN')`。
- **建议验收条件**：
  - 适当增大只读快照连接超时（例如 `timeout=10` 并配 `PRAGMA busy_timeout=10000`），或捕获并区分 `database_locked` 与真实文件不可读，避免常驻写入高峰期误报 `database_snapshot_unavailable`。

---

## 三、业务观察与延续交接参考（供后端排查时同步参考）

- **IT 之家 64/64 `BLOCK` 现象说明**：
  - 本次 IT 之家 64 篇稿件（含具身智能 30 篇）经 `relevance-prefilter-v9.txt` 严格审查后均判 `BLOCK`（0 公开）。经人工回看，大部分确属消费电子、商业营收或非警务机器人新闻，拦截符合现行“警务实战/公共安全直接应用或明确迁移路径”的既定口径；同时也有少量上游安全/标准/基座类稿件被一并拦下（例如 12-10 [OpenAI AI 文本水印 textGrain 研究](https://www.ithome.com/1/039/685.htm)、12-02 [我国拟制定人形机器人伦理设计要求标准](https://www.ithome.com/1/036/037.htm)、12-09 [蚂蚁百灵开源信息抽取模型 LingDT-Decision-Fast-1.0](https://www.ithome.com/1/039/049.htm)、12-09 [地平线 HWM-0 具身基座世界模型](https://www.ithome.com/1/039/545.htm)、12-08 [千寻智能 Spirit v1.8](https://www.ithome.com/1/038/765.htm) 及 12-09 NIST [超级智能风险管理框架草案](https://www.nist.gov/news-events/news/2026/12/nist-drafts-updated-super-intelligence-risk-management-framework-seeks)）。当前按设计保持 0 误推，后续是否微调上游 `potential` 口径由团队按业务需求决定。
- **既有交接项状态**：
  - `police-science` 本机访问 `/news/` 与 `/sitemap.xml` 再次被站点 JS 反爬挑战页拦截（`One moment, please...`），覆盖仍未闭合。
  - 昨日 [12-09 对账与后端交接](backend-feedback-and-reconciliation-2026-12-09.md) 中的 `editorial_copy.py` 非人民币/通用数量级校验（卡住 2 篇 12-04 Biometric Update 稿）、AI 周报/月报接口（404）与 `_stage_qualified` 否定前缀问题在 `0c218db` 中尚未改动，继续保留在后端待办中。
