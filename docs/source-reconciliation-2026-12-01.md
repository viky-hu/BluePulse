# 12 月 1 日 16 个信源对账

北京时间 2026 年 11 月 27 日至 12 月 1 日 21:00 实际复核时已发布的稿件。表内数量按每源规范 URL 去重，首发与原有文章更新分开。官网已公开且只标日期的当日稿计入。列表数字来自本次原站响应，覆盖判断同时使用原站日期、分页证据及 Worker 窗口记录。[后端复现与本机操作](backend-feedback-collection-recovery-2026-12-01.md)

| 信源 | 原站核实新稿 | 库内／当前评审 | 公开／精选 | 原站证据与覆盖限制 |
| --- | ---: | ---: | ---: | --- |
| GOV.UK Home Office | 9 | 9／9 | 0／0 | 搜索结果的 17 个正文入口用内容 API 核对，9 篇在窗口首发、8 篇此前首发。另有 3 条旧统计预告更新，其中 1 条已经取消，2 条有未来发布日期。[Home Office 官方搜索 API](https://www.gov.uk/api/search.json?filter_organisations=home-office&order=-public_timestamp&count=100&fields=title,description,link,public_timestamp,content_store_document_type&filter_public_timestamp=from:2026-11-26) |
| NIST Public Safety | 0 | 0／0 | 0／0 | RSS 和 3 个官方主题的最新可见新闻为 11 月 18 日。[官方主题之一](https://www.nist.gov/news-events/news-updates/topic/249461) |
| NIST Forensic Science | 0 | 0／0 | 0／0 | RSS 和官方主题首页中最新可见新闻 10 月 8 日。[官方主题](https://www.nist.gov/news-events/news-updates/topic/248616) |
| NIST Information Technology | 0 | 0／0 | 0／0 | RSS 和官方主题首页中最新可见新闻 11 月 19 日。[官方主题](https://www.nist.gov/news-events/news-updates/topic/249421) |
| NIST Standards | 0 | 0／0 | 0／0 | RSS 和 3 个官方主题的最新可见新闻为 11 月 24 日。[官方主题之一](https://www.nist.gov/news-events/news-updates/topic/249341) |
| HTX News | 1 | 1／1 | 0／0 | 官方新闻 API 本页最早到 10 月 20 日，Worker 首轮达到窗口边界。11 月 30 日稿已评审。[原站新闻](https://www.htx.gov.sg/whats-happening/all-news---events/all-news) |
| Police Science & Technology | 公开目录 0，本机全量未确认 | 0／0 | 0／0 | 独立网页核对显示目录最新为 11 月 5 日。本机请求仍返回验证页和非 XML sitemap。[原站目录](https://science.police.uk/news-and-events/news/) |
| NPCC News | 1 | 1／1 | 0／0 | 原站给出 12 月 1 日，业务库当日 19:44 已收录。[原始报道](https://news.npcc.police.uk/releases/policing-responds-to-recommendations-from-angiolini-inquiry-on-tackling-violence-against-women-and-girls-in-public-spaces) |
| 江苏省公安厅警务动态 | 7 | 7／7 | 4／0 | 11 月 27 日 5 篇，12 月 1 日 2 篇。4 篇停机前已公开，11 月 28 日刊引用。[官方栏目](https://gat.jiangsu.gov.cn/col/col6372/index.html) |
| Police Digital Service | 0 | 0／0 | 0／0 | 公开博客最新可见稿 11 月 23 日，日期约束后的官方 REST 列表为空。[公开博客](https://pds.police.uk/welcome/blog/) |
| Biometric Update Law Enforcement | 2 | 2／2 | 0／0 | 执法栏目和 RSS 中有两篇，两篇均入库并完成评审。[执法栏目 RSS](https://www.biometricupdate.com/biometric-news/law-enforcement/feed) |
| StateScoop Law Enforcement Technology | 0 | 0／0 | 0／0 | 执法标签 REST 最新一篇为美东 10 月 14 日。辅助标签也早于窗口。[官方执法标签 REST](https://statescoop.com/wp-json/wp/v2/posts?tags=14&per_page=20&_fields=link,date,date_gmt,title) |
| Europol Newsroom | 1 | 1／1 | 0／0 | 官方新闻室两页和 RSS 对照，12 月 1 日 1 篇，已在 19:44 入库并评审。[官方新闻室](https://www.europol.europa.eu/media-press/newsroom) |
| SPF Police Life | 6 | 6／6 | 0／0 | 11 月 27 日 1 篇，11 月 30 日 3 篇，12 月 1 日 2 篇。六篇均已补回。全量归档禁止机器人读取。[官网 Media Hub 的 Police Life 清单](https://www.police.gov.sg/media-hub) |
| 南京市公安局警务动态 | 2 | 2／2 | 0／0 | 11 月 30 日两篇在 20:10 首次采集后入库。首轮报告 `first_import_limit`，本窗官网首页新稿已逐条对上。[官方栏目](https://gaj.nanjing.gov.cn/jwdt/) |
| 苏州市公安局警务动态 | 0 | 0／0 | 0／0 | 已登记栏目首页最新为 11 月 25 日。市政府转载属于其他栏目。苏州公安采集器首轮仍记录 `first_import_limit`。[公安局已登记栏目](https://gonganju.suzhou.gov.cn/gaj/jwdt/nav_list.shtml) |
| 合计 | 29 | 29／29 | 4／0 | Police Science 的本机访问和 Police Life 全量归档覆盖仍有限。 |

## 本次补抓的 6 篇

六篇均由 Worker 抓取原文全文、保留原站日期并完成当前修订初筛。每篇各发出一次 HTTP 请求，全部返回 200。

| 原站日期 | 原文 | 当前初筛和公开状态 |
| --- | --- | --- |
| 11 月 27 日 | [National SaferSG Awards Ceremony 2026](https://www.police.gov.sg/media-hub/police-life/2026/11/national-safersg-awards-ceremony-2026--celebrating-our-partners-in-keeping-singapore-safe) | `BLOCK`，社区和志愿服务表彰。未公开。 |
| 11 月 30 日 | [Faces of SPF: UAV Officer SI Maisurah Binte Md Rahim](https://www.police.gov.sg/media-hub/police-life/2026/11/faces-of-spf--uav-officer-si-maisurah-binte-md-rahim) | `BLOCK`，模型判断以人物和培训介绍为主，热成像等能力的技术展开不足。未公开。 |
| 11 月 30 日 | [Crimewatch at 40](https://www.police.gov.sg/media-hub/police-life/2026/11/crimewatch-at-40) | `BLOCK`，电视节目历史和宣传回顾。未公开。 |
| 11 月 30 日 | [No Room for Vice](https://www.police.gov.sg/media-hub/police-life/2026/11/no-room-for-vice) | `BLOCK`，行动叙述缺可迁移技术信息。未公开。 |
| 12 月 1 日 | [Beyond Our Shores](https://www.police.gov.sg/media-hub/police-life/2026/12/beyond-our-shores--my-voyage-aboard-itsukushima-2026) | `BLOCK`，随船训练个人经历，未展开具体警务技术。未公开。 |
| 12 月 1 日 | [Keeping Youths Away from Gangs](https://www.police.gov.sg/media-hub/police-life/2026/12/keeping-youths-away-from-gangs) | `BLOCK`，青少年教育和社会干预项目。未公开。 |

## 21:38 正式 Worker 全源复跑

按用户要求，用现有启动恢复的调度路径提交 16 个启用信源，常驻 Worker 在业务库执行全部 16 个任务。列表候选计数包含同一材料的重复发现和已知旧稿。各源沿用自身检查点，这一轮不能单独用来证明 11 月 27 日以来的完整覆盖。

| 信源 | 列表候选计数 | 新入库 | 本轮状态 |
| --- | ---: | ---: | --- |
| Biometric Update 执法栏目 | 10 | 0 | 完成 |
| Europol Newsroom | 12 | 0 | 完成 |
| GOV.UK Home Office | 0 | 0 | HTTP 503 |
| HTX News | 10 | 0 | 完成 |
| 江苏省公安厅警务动态 | 999 | 0 | 完成，含历史列表候选 |
| 南京市公安局警务动态 | 15 | 0 | 完成 |
| NIST Forensic Science | 55 | 0 | 主题覆盖完成，补充 RSS 归档截断 |
| NIST Information Technology | 53 | 0 | 主题覆盖完成，补充 RSS 归档截断 |
| NIST Public Safety | 103 | 0 | 主题覆盖完成，补充 RSS 归档截断 |
| NIST Standards | 104 | 0 | 主题覆盖完成，补充 RSS 归档截断 |
| NPCC News | 24 | 1 | 完成，原文为 11 月 23 日，初筛 `BLOCK` |
| Police Digital Service | 49 | 0 | 完成 |
| Police Science & Technology | 0 | 0 | `invalid_sitemap` |
| SPF Police Life | 1 | 0 | 部分覆盖，首页标题筛选后仅一条已知稿 |
| StateScoop 执法科技 | 30 | 0 | 完成 |
| 苏州市公安局警务动态 | 15 | 0 | 完成 |
| 合计 | 1,480 | 1 | 11 月 27 日以来新增入库 0 篇 |

GOV.UK 在现有退避计时结束后于 21:49 自动重试成功，返回 27 条列表候选，新增入库与正文任务均为 0。该结果单独记为重试，未计入上表首轮合计。

### 21:42 隔离库历史重放

离停机最近的可用早期快照是 11 月 18 日的业务备份。复制到独立 SQLite，再通过现有注册函数对齐当前 16 源。使用已有 `collection_recovery replay` 执行正式采集器与正文队列，统计 11 月 27 日至本轮核查时按原站日期核实的稿件。

全源列表任务结束，15 源完成、Police Science 失败。列表候选合计 1,783 条。得到核查日期范围内 **23 篇有全文的稿件**，其中 GOV.UK 9、江苏公安 7、Biometric Update 2、南京公安 2、Europol 1、HTX 1、NPCC 1。23 个规范 URL 均已存在于业务库。重放没有找出此前对账外的已确认新稿。

此前对账的另 6 篇都是 Police Life。它们仍未由这轮现有适配器自动进入隔离库，但都有可核实原文，并已通过业务 Worker 实际补抓和评审。全量归档访问和 Police Science 本机采集覆盖仍有限。隔离重放没有调用模型，超时、待发布和缺正文的延期任务由现有机制记录。本机机器可读证据为 `backend/data/collection-audit-2026-12-01/replay-comparison-2138.json`。

## 仍未闭合

- **Police Life 全量归档。** 本机跨停机前后的窗口缺少完整枚举证据。公开首页可验证上述条目，也可能遗漏已经从首页换下的稿件。[公开首页](https://www.police.gov.sg/Media-Hub/Police-Life)
- **Police Science。** 独立网页读取的公开新闻列表最新为 11 月 5 日。本机新闻页和 sitemap 仍返回访问验证或 HTML，原始响应已保留。[原站新闻](https://science.police.uk/news-and-events/news/)

## 29 篇逐篇核验明细

原站时间和回执时间以北京时间显示。原文只有日期时保留日级精度。入库归属以本轮 20:35 的业务库备份比对，初筛时间取自当前材料修订的真实请求回执。列出了 29 个唯一原文链接。

| 原站发布时间 | 信源 | 原文 | 入库 | 初筛请求时间 | 裁决 |
| --- | --- | --- | --- | --- | --- |
| 11-27 | Singapore Police Force Police Life | National SaferSG Awards Ceremony 2026: Celebrating Our Partners in Keeping Singapore Safe [原文](https://www.police.gov.sg/media-hub/police-life/2026/11/national-safersg-awards-ceremony-2026--celebrating-our-partners-in-keeping-singapore-safe) | 本轮补入 | 12-01 20:40:34 | BLOCK，未公开 |
| 11-27 10:09 | 江苏省公安厅警务动态 | 盐城公安全链条反诈守护群众“钱袋子” [原文](https://gat.jiangsu.gov.cn/art/2026/11/27/art_6372_11866221.html) | 备份已有 | 11-27 10:38:22 | PASS，公开 |
| 11-27 10:12 | 江苏省公安厅警务动态 | 无锡公安合成作战提升“小案快破”加速度 [原文](https://gat.jiangsu.gov.cn/art/2026/11/27/art_6372_11866224.html) | 备份已有 | 11-27 10:38:21 | PASS，公开 |
| 11-27 10:15 | 江苏省公安厅警务动态 | 南通公安依托“智办合伙人”机制做实便民利企 [原文](https://gat.jiangsu.gov.cn/art/2026/11/27/art_6372_11866226.html) | 备份已有 | 11-27 10:38:21 | PASS，公开 |
| 11-27 10:16 | 江苏省公安厅警务动态 | 泰州公安“苏警安新”服务队助青少年健康成长 [原文](https://gat.jiangsu.gov.cn/art/2026/11/27/art_6372_11866228.html) | 备份已有 | 11-27 10:38:19 | BLOCK，未公开 |
| 11-27 10:17 | 江苏省公安厅警务动态 | 江苏公安系统治理抓源头全链打击净环境 [原文](https://gat.jiangsu.gov.cn/art/2026/11/27/art_6372_11866230.html) | 备份已有 | 11-27 10:38:24 | PASS，公开 |
| 11-27 21:48 | GOV.UK Home Office | International Symposium on Lawful Access 2026 [原文](https://www.gov.uk/government/publications/international-symposium-on-lawful-access-2026) | 备份已有 | 12-01 15:35:58 | BLOCK，未公开 |
| 11-27 22:37 | GOV.UK Home Office | Nearly £100 million boost to tackle violence against women and girls [原文](https://www.gov.uk/government/news/nearly-100-million-boost-to-tackle-violence-against-women-and-girls) | 备份已有 | 12-01 15:35:49 | BLOCK，未公开 |
| 11-28 02:48 | Biometric Update Law Enforcement | Live facial recognition procurement under scrutiny in UK policing inquiry [原文](https://www.biometricupdate.com/202611/live-facial-recognition-procurement-under-scrutiny-in-uk-policing-inquiry) | 备份已有 | 12-01 15:36:06 | BLOCK，未公开 |
| 11-30 | HTX News | HTX rocks out at seventh anniversary Annual Dinner and Dance 2026 [原文](https://www.htx.gov.sg/whats-happening/all-news---events/all-news/2026/htx-rocks-out-at-seventh-anniversary-annual-dinner-and-dance-2026) | 备份已有 | 12-01 15:35:49 | BLOCK，未公开 |
| 11-30 | Singapore Police Force Police Life | Crimewatch at 40 [原文](https://www.police.gov.sg/media-hub/police-life/2026/11/crimewatch-at-40) | 本轮补入 | 12-01 20:40:30 | BLOCK，未公开 |
| 11-30 | Singapore Police Force Police Life | Faces of SPF: UAV Officer SI Maisurah Binte Md Rahim [原文](https://www.police.gov.sg/media-hub/police-life/2026/11/faces-of-spf--uav-officer-si-maisurah-binte-md-rahim) | 本轮补入 | 12-01 20:40:30 | BLOCK，未公开 |
| 11-30 | Singapore Police Force Police Life | No Room for Vice [原文](https://www.police.gov.sg/media-hub/police-life/2026/11/no-room-for-vice) | 本轮补入 | 12-01 20:40:32 | BLOCK，未公开 |
| 11-30 10:36 | 南京市公安局警务动态 | 赴“警”彩之约，学安全妙招 [原文](https://gaj.nanjing.gov.cn/jwdt/202611/t20261130_6051565.html) | 备份已有 | 12-01 20:10:54 | BLOCK，未公开 |
| 11-30 10:38 | 南京市公安局警务动态 | 平安，南京城市活力的底气 [原文](https://gaj.nanjing.gov.cn/jwdt/202611/t20261130_6051568.html) | 备份已有 | 12-01 20:10:52、12-01 20:17:09 | BLOCK，未公开 |
| 11-30 17:51 | GOV.UK Home Office | Licensing of crossbows and other controls [原文](https://www.gov.uk/government/consultations/licensing-of-crossbows-and-other-controls) | 备份已有 | 12-01 15:35:54 | BLOCK，未公开 |
| 11-30 20:20 | GOV.UK Home Office | Tougher crossbow controls to protect lives [原文](https://www.gov.uk/government/news/tougher-crossbow-controls-to-protect-lives) | 备份已有 | 12-01 15:35:56 | BLOCK，未公开 |
| 12-01 | NPCC News | Policing responds to Angiolini Inquiry recommendations [原文](https://news.npcc.police.uk/releases/policing-responds-to-recommendations-from-angiolini-inquiry-on-tackling-violence-against-women-and-girls-in-public-spaces) | 备份已有 | 12-01 19:44:17 | BLOCK，未公开 |
| 12-01 | Singapore Police Force Police Life | Beyond Our Shores: My Voyage Aboard ITSUKUSHIMA 2026 [原文](https://www.police.gov.sg/media-hub/police-life/2026/12/beyond-our-shores--my-voyage-aboard-itsukushima-2026) | 本轮补入 | 12-01 20:59:18 | BLOCK，未公开 |
| 12-01 | Singapore Police Force Police Life | Keeping Youths Away from Gangs [原文](https://www.police.gov.sg/media-hub/police-life/2026/12/keeping-youths-away-from-gangs) | 本轮补入 | 12-01 20:59:20 | BLOCK，未公开 |
| 12-01 01:13 | GOV.UK Home Office | Youth diversion orders [原文](https://www.gov.uk/government/publications/youth-diversion-orders) | 备份已有 | 12-01 15:35:50 | BLOCK，未公开 |
| 12-01 01:36 | Biometric Update Law Enforcement | Scottish ministers call for wider biometrics oversight [原文](https://www.biometricupdate.com/202611/scottish-ministers-call-for-wider-biometrics-oversight) | 备份已有 | 12-01 15:36:02 | BLOCK，未公开 |
| 12-01 17:22 | 江苏省公安厅警务动态 | 江苏公安发布交通安全领域5起典型刑事案例 [原文](https://gat.jiangsu.gov.cn/art/2026/12/1/art_6372_11868044.html) | 备份已有 | 12-01 17:43:28 | BLOCK，未公开 |
| 12-01 17:22 | 江苏省公安厅警务动态 | 江苏省公安厅召开厅党委（扩大）会传达学习省第十五次党代会精神 [原文](https://gat.jiangsu.gov.cn/art/2026/12/1/art_6372_11868048.html) | 备份已有 | 12-01 17:43:28 | BLOCK，未公开 |
| 12-01 17:30 | GOV.UK Home Office | Understanding patterns of non-contact sexual offending [原文](https://www.gov.uk/government/publications/understanding-patterns-of-non-contact-sexual-offending) | 备份已有 | 12-01 17:43:32 | BLOCK，未公开 |
| 12-01 17:48 | GOV.UK Home Office | Tech companies urged to step up action to protect Brits from online scams [原文](https://www.gov.uk/government/news/tech-companies-urged-to-step-up-action-to-protect-brits-from-online-scams) | 备份已有 | 12-01 18:44:03 | BLOCK，未公开 |
| 12-01 18:13 | GOV.UK Home Office | How police forces respond to non-contact sexual offences [原文](https://www.gov.uk/government/publications/how-police-forces-respond-to-non-contact-sexual-offences) | 备份已有 | 12-01 18:44:05 | BLOCK，未公开 |
| 12-01 19:00 | Europol Newsroom | 19 arrested in EUR 153 million fuel fraud crackdown [原文](https://www.europol.europa.eu/media-press/newsroom/news/19-arrested-in-eur-153-million-fuel-fraud-crackdown) | 备份已有 | 12-01 19:44:15 | BLOCK，未公开 |
| 12-01 19:30 | GOV.UK Home Office | Updates and announcements for Home Office statistics [原文](https://www.gov.uk/government/publications/updates-and-announcements-for-home-office-statistics) | 备份已有 | 12-01 19:44:11 | BLOCK，未公开 |
