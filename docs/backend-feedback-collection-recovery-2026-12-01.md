# 12 月 1 日本机新闻补抓与后端交接

提交 `e807c68`，Windows 本机，时区 Asia/Shanghai。事故对账从 2026 年 11 月 27 日 00:00 到 12 月 1 日 15:35:34，扩展到本次核查开始时刻 20:35:05。数据来自反馈人的本机业务库和公开原站。后端工作者需要使用同版本及对应证据复现。

## 本机补抓结果

| 口径 | 结果 |
| --- | ---: |
| 事故截止前可确认的原站首发稿 | 19 篇 |
| 扩展截止前可确认的原站首发稿 | 27 篇 |
| 现场备份中已存在 | 23 篇 |
| 本次通过现有回补队列新入库 | 4 篇 |
| 扩展窗口稿件完成当前修订评审 | 27 篇 |
| 对应当前修订的实际初筛 HTTP 请求 | 28 次 |
| 当前裁决 | 4 篇 `PASS`、23 篇 `BLOCK`、0 篇 `UNKNOWN` |
| 扩展窗口内公开／精选 | 4 篇／0 篇 |
| 本次回补带来的新增公开／精选／日报引用 | 0 篇／0 篇／0 篇 |

另有 Police Life 两篇原文只标 12 月 1 日，首次独立取证晚于 20:35:05，仍无法证明它们在固定截止点前已发布。原站共查到 29 篇，27 篇可归入固定窗口，2 篇单列。Police Life 全量归档和 Police Science 的本机访问仍存在缺口，因此 27 篇是可证实数量。[16 源对账与未闭合条目](source-reconciliation-2026-12-01.md)

15:35 这次启动首轮发起了 14 个信源任务，13 个返回 `completed`，其中 12 个整体列表覆盖显示 `complete`。16:42 再启动前，库内新增 11 篇材料，13 次真实初筛全判 `BLOCK`，新增公开 0 篇。这组运行量包含旧文修订和新稿，和按首发日期统计的 19 篇、27 篇是不同口径。当前查到的 4 篇公开稿均是停机前已入库的 11 月 27 日江苏公安稿。

本机执行现有 `cli backup`，生成 `backend/data/backups/bluepulse-20261201T123507207988Z.sqlite3`。`Pulse.bat --check-health` 和 `--probe-model` 显示 API、Web、Worker 就绪，Worker 的采集、评审和全文翻译开启，目标库与规则版本指纹吻合，模型可从提供方 `/models` 列出。诊断工具在受限环境内的 DNS 和套接字错误，经 Windows 实际运行环境复测消失。原站的访问限制单独记录。保留了当时正在运行的实例。

数据库记录显示，16:35、17:43、18:43 三个时段分别有自动调度批次，每轮涉及 13 个当时到期的信源。19:44 至 19:54 有 14 个信源执行，其中 Police Science 失败。执行本次补抓期间，20:44 至 20:46 又观察到 12 个到期信源自动完成。各源按自身计划到期，南京与苏州在 20:10 首次运行后，下次原计划约为 21:10。可证实的是上述连续调度记录，运行观察时长未达到 24 小时。

## 可交给后端复现的问题

### 1. 空库一键启动只注册 14 个启用信源

**归因为启动清单代码。** 在新建隔离 SQLite 库执行一键启动使用的 `python -m bluepulse_backend.cli initialize --local-live`，读取 `sources`。采集器注册表有 16 个启用规格，空库只注册 14 个启用信源，缺失 `nanjing-police` 和 `suzhou-police`。初始化遍历 `SOURCES`，两个城市只存在于 `SOURCE_REGISTRY`。业务库后来已登记这两源，摘录与站内全文许可已设，精选门槛均为 `NULL`。因此现有业务库的 16 源状态无法证明空库启动也有 16 源。

**验收用例。** 空库走实际启动初始化，16 个已确认信源入库并被首轮调度，中国政府采购网保持停用。用已有库再次启动，核对两地信源的默认分级、精选门槛以及管理员明确设置的保留情况。[启动同步入口](../backend/bluepulse_backend/cli.py) · [采集器注册表](../backend/bluepulse_backend/source_collection.py)

### 2. Police Life 的补抓下界、归档限制与标题过滤叠加

**归因涉及后端和原站。** 11 月 27 日的最后一次采集尝试在 21:48 左右，未形成可用的入口检查点。12 月 1 日 15:35 的首轮恢复将窗口起点放在 11 月 29 日 15:35 左右。官网禁止机器人访问全量归档接口，现有代码退回公开首页。首轮报告识别到 19 个链接，标题词规则只保留了 1 条已存在的旧稿。独立读取首页和原文后确认，实际至少有 4 篇窗口内首发稿在备份库中全无记录，其中一篇标题明确含 `UAV`。四篇均使用同一生产 Worker 的详情提取与模型流水线成功处理，证明有可访问的原文可进入评审。

**验收用例。** 用本次首页快照和 4 篇详情做回放。启动补抓应保留最后可证实覆盖点到启动时的缺口。正文可访问的频道稿均应得到明确去向。记录 `robots_disallowed`、首页只覆盖样本、标题门禁与正文抓取的区别。对只给日期的稿保留原精度，并显式记录无法确定的时间边界。[补抓窗口计算](../backend/bluepulse_backend/worker.py) · [Police Life 现有适配器](../backend/bluepulse_backend/spf_source.py)

### 3. Police Science 在本机收到验证页，站图回退也收到 HTML

**归因首先是原站访问条件，适配器回退诊断可改进。** 当前 Windows 环境 DNS 正常。使用实际 Worker 请求方式复测，`robots.txt` 多次同址 HTTP 301，新闻页 HTTP 200 但正文触发 `source_access_challenge`，`sitemap.xml` 也为 HTTP 200 `text/html`。现有适配器把这份 HTML 交给 XML 解析，最终仅记录 `invalid_sitemap`，候选为 0。独立留存的另一轮请求中，列表还出现过 TLS 握手超时。两条公开入口在本机均无法证实区间覆盖。

**验收用例。** 复放列表验证页与对应 HTML 站图，运行记录同时保留列表访问失败原因、站图响应类型和原窗口。若另有原站允许的公开入口，用真实结果证明覆盖。浏览器或异地能看到公开列表应单独作为对照证据。[Police Science 新闻目录](https://science.police.uk/news-and-events/news/) · [现有回退路径](../backend/bluepulse_backend/police_science_source.py)

### 4. GOV.UK 已取消的统计预告仍按未来发布日期排队

**归因是后端状态判断。** GOV.UK 页面和官方内容 API 都确认该统计预告在 12 月 1 日取消。API 同时返回 `cancelled_at=2026-12-01T11:30:59Z` 和原 `release_timestamp=2026-12-31T23:59:59Z`。采集器按未来发布日期返回 `statistics_not_yet_released`，业务任务推迟至北京时间 2027 年 1 月 1 日 07:59:59。它是取消记录，已从本次首发稿数量排除。另两项仍确有未来发布时间，继续等原站发布。

**验收用例。** 输入同一份同时含取消时间和未来发布时间的原站 JSON，确认进入明确取消状态，未来的未取消统计稿仍正常延期。[GOV.UK 公告](https://www.gov.uk/government/statistics/announcements/operation-of-police-powers-under-the-terrorism-act-2000-quarterly-update-to-september-2026) · [官方内容 API](https://www.gov.uk/api/content/government/statistics/announcements/operation-of-police-powers-under-the-terrorism-act-2000-quarterly-update-to-september-2026) · [详情判断](../backend/bluepulse_backend/live_sources.py)

### 5. 旧稿精选门槛和历史清单覆盖范围

**归因是现有后端规则，与本轮发布数量分开验证。** 现有历史清单只认 `SOURCES`，南京、苏州只能走常驻调度，历史清单没有这两源的合法入口。现有审计还要求只有日期的材料在窗口内完整覆盖其原站自然日。这是本轮两篇 Police Life 当日稿不能经现有命令提交的原因。直接调用 `publication.selected`，用完全相同的合格材料只改变时间分类，`fresh` 返回 true，`historical` 和 `backfill` 返回 false。归组也提前跳过历史分类。四篇实际补稿都判为 `BLOCK`，本次没有在业务库出现可验证的高分历史补稿或新增日报引用。

**验收用例。** 构造一篇正文完整、达到精选阈值的停机补稿，经正式流程核对按原日期进入全部动态和精选、按既有刊期规则进入对应日报、保留旧刊版本。其实际发现和发布时间独立保存，热点按当前窗口的真实时间计算。另用一条城市源历史清单和一条仅有日期的边界稿验证有可解释的处置结果。[清单验证](../backend/bluepulse_backend/collection_recovery.py) · [精选规则](../backend/bluepulse_backend/publication.py) · [日报归期](../backend/bluepulse_backend/daily_inputs.py)

### 6. 评审拒收样本和模型响应完整性

**属于编辑判断复核和提供方响应两类。** 英国议会专项调查的相关报道已抓取并完成初筛，裁决认为未提供足够技术方法或信息量。请按现行「实质性技术治理」标准核对正文及裁决依据，结合校准样本判定。南京当窗两稿均已有当前裁决，其中一篇经历一次 HTTP 200 但 `provider_output_truncated`，随后当前修订已得到 `BLOCK`。这也是 27 篇稿件对应 28 次初筛 HTTP 请求的来源。四篇手动回补均各有一次成功判定，全部为 `BLOCK`，其后的归组任务结束，无后续评分请求。

**验收用例。** 针对同一原文检查模型输入版本、结构化状态和编辑理由。针对提供方截断响应，确认回执可查，任务状态能区分响应到达、截断失败与后来完成。[英国议会公告](https://committees.parliament.uk/committee/83/home-affairs-committee/news/219187/new-inquiry-technology-in-policing) · [已采集报道](https://www.biometricupdate.com/202611/live-facial-recognition-procurement-under-scrutiny-in-uk-policing-inquiry)

## 本机验收与证据

- 原站采集入口、响应、SHA-256、备份前后对账、Worker 批次与匿名 API 验证保存在本机 `backend/data/collection-audit-2026-12-01/`。事故窗口的记录与补抓后的记录均保留。未记录模型凭据。
- 通过 `source_audit` 生成清单，`collection_recovery queue` 预览 4 篇、1 批，再用 `--apply` 提交。采集批次 ID 为 `9e0b1da9-abd6-4c42-9e6e-5a1c83a7c678`。4 个详情任务完成。补后审计的 4 项均为 `stored`，剩余清单候选为 0，相同清单再次预览排队为 0。全量归档未闭合状态仍保留。
- 本机 `/all`、`/`、`/daily` 和指定期号返回 HTTP 200。七天全部动态接口找到了窗口内已有的 4 篇，精选接口返回 0 张卡片。11 月 28 日刊包含这 4 篇 11 月 27 日原始稿件，11 月 29 日至 12 月 1 日刊没有本窗口新增的公开引用。补入的 4 篇在匿名详情均返回 HTTP 404，与拒收状态一致。
- 本机已完成可确认且受现有工具支持的四篇补抓。两篇当日边界稿、Police Life 归档、Police Science 本机可达覆盖仍未闭合。现有代码缺陷和评审样本交由后端核查。本次仓库交付只有报告和对账表。
