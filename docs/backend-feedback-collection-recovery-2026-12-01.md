# 12 月 1 日本机新闻补抓与后端交接

提交 `e807c68`，Windows 本机。核查范围是北京时间 **2026 年 11 月 27 日至 12 月 1 日 21:00 实际复核时已发布的稿件**，包含 12 月 1 日当日稿。原站若只给日期，以官网已发布且正文可查为证据，保留日期精度。12 月 1 日 15:35 是第一次启动时刻，用于排查当轮运行。

## 本机补抓结果

| 口径 | 结果 |
| --- | ---: |
| 11 月 27 日至 12 月 1 日实际复核时已证实的原站首发稿 | 29 篇 |
| 现场备份中已存在 | 23 篇 |
| 本次新补抓入库 | 6 篇 |
| 完成当前修订评审 | 29 篇 |
| 对应当前修订的实际初筛 HTTP 请求 | 30 次 |
| 当前裁决 | 4 篇 `PASS`、25 篇 `BLOCK`、0 篇 `UNKNOWN` |
| 核查期间原发稿公开／精选 | 4 篇／0 篇 |
| 本次回补带来的新增公开／精选／日报引用 | 0 篇／0 篇／0 篇 |

首次操作误用 20:35:05 作补抓终点，漏掉 Police Life 两篇原站已发布、只标 12 月 1 日的稿件。两篇已在 20:59 由现有 Worker 重新抓取详情并逐篇完成真实模型调用，均判为 `BLOCK`。复核时可证实的 29 篇已全部处理。Police Life 全量归档和 Police Science 的本机访问仍有覆盖限制。[16 源对账与未闭合条目](source-reconciliation-2026-12-01.md)

15:35 这次启动首轮发起了 14 个信源任务，13 个返回 `completed`，其中 12 个整体列表覆盖显示 `complete`。16:42 再启动前，库内新增 11 篇材料，13 次真实初筛全判 `BLOCK`，新增公开 0 篇。这组运行量包含旧文修订和新稿。当前查到的 4 篇公开稿均是停机前已入库的 11 月 27 日江苏公安稿。

本机执行现有 `cli backup`，生成 `backend/data/backups/bluepulse-20261201T123507207988Z.sqlite3`。`Pulse.bat --check-health` 和 `--probe-model` 显示 API、Web、Worker 就绪，Worker 的采集、评审和全文翻译开启，目标库与规则版本指纹吻合，模型可从提供方 `/models` 列出。诊断工具在受限环境内的 DNS 和套接字错误，经 Windows 实际运行环境复测消失。原站的访问限制单独记录。保留了当时正在运行的实例。

数据库记录显示，16:35、17:43、18:43 三个时段分别有自动调度批次，每轮涉及 13 个当时到期的信源。19:44 至 19:54 有 14 个信源执行，其中 Police Science 失败。执行本次补抓期间，20:44 至 20:46 又观察到 12 个到期信源自动完成。各源按自身计划到期，南京与苏州在 20:10 首次运行后，下次原计划约为 21:10。可证实的是上述连续调度记录，运行观察时长未达到 24 小时。

## 可交给后端复现的问题

### 1. 空库一键启动只注册 14 个启用信源

**归因为启动清单代码。** 在新建隔离 SQLite 库执行一键启动使用的 `python -m bluepulse_backend.cli initialize --local-live`，读取 `sources`。采集器注册表有 16 个启用规格，空库只注册 14 个启用信源，缺失 `nanjing-police` 和 `suzhou-police`。初始化遍历 `SOURCES`，两个城市只存在于 `SOURCE_REGISTRY`。业务库后来已登记这两源，摘录与站内全文许可已设，精选门槛均为 `NULL`。因此现有业务库的 16 源状态无法证明空库启动也有 16 源。

**验收用例。** 空库走实际启动初始化，16 个已确认信源入库并被首轮调度，中国政府采购网保持停用。用已有库再次启动，核对两地信源的默认分级、精选门槛以及管理员明确设置的保留情况。[启动同步入口](../backend/bluepulse_backend/cli.py) · [采集器注册表](../backend/bluepulse_backend/source_collection.py)

### 2. Police Life 的补抓下界、归档限制与标题过滤叠加

**归因涉及后端和原站。** 11 月 27 日的最后一次采集尝试在 21:48 左右，未形成可用的入口检查点。12 月 1 日 15:35 的首轮恢复将窗口起点放在 11 月 29 日 15:35 左右。官网禁止机器人访问全量归档接口，现有代码退回公开首页。首轮报告识别到 19 个链接，标题词规则只保留了 1 条已存在的旧稿。独立读取首页和原文确认，11 月 27 日至 12 月 1 日实际复核时至少有 6 篇在备份库中全无记录，其中一篇标题明确含 `UAV`。六篇均经现有生产 Worker 提取详情和运行模型。

**验收用例。** 用本次首页快照和 6 篇详情做回放。启动补抓应保留最后可证实覆盖点到启动时的缺口。正文可访问的频道稿均应得到明确去向。记录 `robots_disallowed`、首页只覆盖样本、标题门禁与正文抓取的区别。当日稿只给日期且官网已发布时，保留原有精度并送审。[补抓窗口计算](../backend/bluepulse_backend/worker.py) · [Police Life 现有适配器](../backend/bluepulse_backend/spf_source.py)

### 3. Police Science 在本机收到验证页，站图回退也收到 HTML

**归因首先是原站访问条件，适配器回退诊断可改进。** 当前 Windows 环境 DNS 正常。使用实际 Worker 请求方式复测，`robots.txt` 多次同址 HTTP 301，新闻页 HTTP 200 但正文触发 `source_access_challenge`，`sitemap.xml` 也为 HTTP 200 `text/html`。现有适配器把这份 HTML 交给 XML 解析，最终仅记录 `invalid_sitemap`，候选为 0。独立留存的另一轮请求中，列表还出现过 TLS 握手超时。两条公开入口在本机均无法证实区间覆盖。

**验收用例。** 复放列表验证页与对应 HTML 站图，运行记录同时保留列表访问失败原因、站图响应类型和原窗口。若另有原站允许的公开入口，用真实结果证明覆盖。浏览器或异地能看到公开列表应单独作为对照证据。[Police Science 新闻目录](https://science.police.uk/news-and-events/news/) · [现有回退路径](../backend/bluepulse_backend/police_science_source.py)

### 4. GOV.UK 已取消的统计预告仍按未来发布日期排队

**归因是后端状态判断。** GOV.UK 页面和官方内容 API 都确认该统计预告在 12 月 1 日取消。API 同时返回 `cancelled_at=2026-12-01T11:30:59Z` 和原 `release_timestamp=2026-12-31T23:59:59Z`。采集器按未来发布日期返回 `statistics_not_yet_released`，业务任务推迟至北京时间 2027 年 1 月 1 日 07:59:59。它是取消记录，已从本次首发稿数量排除。另两项仍确有未来发布时间，继续等原站发布。

**验收用例。** 输入同一份同时含取消时间和未来发布时间的原站 JSON，确认进入明确取消状态，未来的未取消统计稿仍正常延期。[GOV.UK 公告](https://www.gov.uk/government/statistics/announcements/operation-of-police-powers-under-the-terrorism-act-2000-quarterly-update-to-september-2026) · [官方内容 API](https://www.gov.uk/api/content/government/statistics/announcements/operation-of-police-powers-under-the-terrorism-act-2000-quarterly-update-to-september-2026) · [详情判断](../backend/bluepulse_backend/live_sources.py)

### 5. 旧稿精选门槛和历史清单覆盖范围

**归因是现有后端规则，与本轮发布数量分开验证。** 现有历史清单只认 `SOURCES`，南京、苏州可走常驻调度，历史清单缺少这两源的入口。清单还要求只有日期的材料在窗口内完整覆盖其原站自然日。这会拒收当天已经公开的日级稿件。本轮发现两例，后续通过现有采集入队函数完成了入库与评审。直接调用 `publication.selected`，用完全相同的合格材料只改变时间分类，`fresh` 返回 true，`historical` 和 `backfill` 返回 false。归组也提前跳过历史分类。本次六篇实际补稿都判为 `BLOCK`，尚无可验证的高分历史补稿或新增日报引用。

**验收用例。** 构造一篇正文完整、达到精选阈值的停机补稿，经正式流程核对按原日期进入全部动态和精选、按既有刊期规则进入对应日报、保留旧刊版本。其实际发现和发布时间独立保存，热点按当前窗口的真实时间计算。另用一条城市源历史清单和一条仅有日期的边界稿验证有可解释的处置结果。[清单验证](../backend/bluepulse_backend/collection_recovery.py) · [精选规则](../backend/bluepulse_backend/publication.py) · [日报归期](../backend/bluepulse_backend/daily_inputs.py)

### 6. 评审拒收样本和模型响应完整性

**属于编辑判断复核和提供方响应两类。** 英国议会专项调查的相关报道已抓取并完成初筛，裁决认为未提供足够技术方法或信息量。请按现行「实质性技术治理」标准核对正文及裁决依据，结合校准样本判定。南京当窗两稿均已有当前裁决，其中一篇经历一次 HTTP 200 但 `provider_output_truncated`，随后当前修订已得到 `BLOCK`。这也是 29 篇稿件对应 30 次初筛 HTTP 请求的来源。六篇补稿均各有一次成功调用，全部为 `BLOCK`，其后的归组任务结束，无后续评分请求。

**验收用例。** 针对同一原文检查模型输入版本、结构化状态和编辑理由。针对提供方截断响应，确认回执可查，任务状态能区分响应到达、截断失败与后来完成。[英国议会公告](https://committees.parliament.uk/committee/83/home-affairs-committee/news/219187/new-inquiry-technology-in-policing) · [已采集报道](https://www.biometricupdate.com/202611/live-facial-recognition-procurement-under-scrutiny-in-uk-policing-inquiry)

### 7. 按日核对空列表及可能漏判的稿件

以北京时间的原站发布日期计，11 月 27 日核见 8 篇、公开 4 篇，28 日核见 1 篇、公开 0 篇，29 日在已核验入口未找到新稿，30 日核见 8 篇、公开 0 篇，12 月 1 日核见 12 篇、公开 0 篇。28 日至 12 月 1 日核实的 21 篇全部收到 `BLOCK`。重要稿件的裁决仍需核对原文。Police Life 全量归档和 Police Science 本机覆盖的限制也影响 29 日的零结果。

- **11 月 30 日南京马拉松安保报道。** 模型理由称技术仅被顺带提及。原文明确说明公安自研模型如何比较往届报警和投诉并影响赛道穿越点设置，也记录另一场大型活动中预警、无人机回传画面与现场调度的实际应用过程。与现行提示词允许有实质技术段落的综合稿相比，这篇有充分理由重新评估是否应进入全部动态。[南京市公安局原稿](https://gaj.nanjing.gov.cn/jwdt/202611/t20261130_6051568.html)
- **北京时间 11 月 28 日的英国实时人脸识别报道。** 模型以未展开技术方法为由判为低价值政策采购稿。原文聚焦专门调查，列明集中采购提案及对系统评估、数据安全和监督的具体问题。需要用现行警务技术治理标准复核。[已采集报道](https://www.biometricupdate.com/202611/live-facial-recognition-procurement-under-scrutiny-in-uk-policing-inquiry) · [英国议会调查范围](https://committees.parliament.uk/committee/83/home-affairs-committee/news/219187/new-inquiry-technology-in-policing)
- **北京时间 12 月 1 日的苏格兰生物识别监管报道。** 模型以未展开技术实现为由拒收。原文及官方审查报告列出了拟覆盖的执法主体和场景，包括英全国性执法机构在苏格兰的应用，以及监狱中相关数据的采集、保留、使用和销毁。应核对模型是否对有实质内容的警务技术治理稿额外要求技术实现细节。[已采集报道](https://www.biometricupdate.com/202611/scottish-ministers-call-for-wider-biometrics-oversight) · [苏格兰政府审查建议](https://www.gov.scot/publications/scottish-biometrics-commissioner-report-commissioners-functions/pages/10/)

### 8. 人工改判为相关后缺少双评分路径

南京公安马拉松安保稿 `02baef8e-5693-402c-b2bf-3655e9f789d9` 已通过现有管理后台人工复核，在本机全部动态公开。原始模型初筛依然为 `BLOCK`，当前修订 2 的 `scores` 为空，模型回执只有预筛。页面或数据库中的重要性默认值 0 没有对应的真实评分。南京公安是 T1 信源，当前库的自动精选门槛尚未设置。

现有研判在模型 `BLOCK` 时直接返回，人工相关性在保存研判结果时参与公开投影。人工确认相关只改变公开资格，现有操作没有为这篇补排双评分。后台人工精选也要求当前修订已有两次独立评分。12 月 1 日截至约 21:43 的本机真实回执有 106 次初筛请求，100 次 HTTP 200。双评分请求为 0 次。

**验收用例。** 构造模型预筛拒收、编辑人工确认相关且正文充足的本稿。保留原模型裁决和人工审计，验证编辑能通过正常入口让当前修订完成两次独立评分，并在组稿完成后按现行规则决定精选。空库启动也应核对南京、苏州的分级和默认精选门槛。[现有模型分步逻辑](../backend/bluepulse_backend/editorial.py) · [后台人工覆盖门槛](../backend/bluepulse_backend/admin_operations.py)

## 本机验收与证据

- 原站采集入口、响应、SHA-256、备份前后对账、Worker 批次与匿名 API 验证保存在本机 `backend/data/collection-audit-2026-12-01/`。事故窗口的记录与补抓后的记录均保留。未记录模型凭据。
- 通过 `source_audit` 生成清单，`collection_recovery queue` 预览 4 篇、1 批，再用 `--apply` 提交。采集批次 ID 为 `9e0b1da9-abd6-4c42-9e6e-5a1c83a7c678`。4 个详情任务完成，回补后再次预览排队为 0。另 2 篇 12 月 1 日稿按原站日级日期调用现有 `admit_page` 入队，登记为有限采集批次 `30561a88-d06e-4da2-b92e-c7db891306a5`，交常驻 Worker 跑正文与评审。原站日期、检查点、模型与发布规则均按原系统处理。
- 本机 `/all`、`/`、`/daily` 和指定期号返回 HTTP 200。七天全部动态接口找到了窗口内已有的 4 篇，精选接口返回 0 张卡片。11 月 28 日刊包含这 4 篇 11 月 27 日原始稿件，11 月 29 日至 12 月 1 日刊没有本窗口新增的公开引用。
- 复核额外保存了 31 个原站入口响应，并使用现有只读预览分别检查苏州和南京。Police Life 归档及 Police Science 本机覆盖限制继续交由后端核查。本次仓库交付为报告与对账表。
