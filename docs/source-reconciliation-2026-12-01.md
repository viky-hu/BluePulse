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

## 仍未闭合

- **Police Life 全量归档。** 本机跨停机前后的窗口缺少完整枚举证据。公开首页可验证上述条目，也可能遗漏已经从首页换下的稿件。[公开首页](https://www.police.gov.sg/Media-Hub/Police-Life)
- **Police Science。** 独立网页读取的公开新闻列表最新为 11 月 5 日。本机新闻页和 sitemap 仍返回访问验证或 HTML，原始响应已保留。[原站新闻](https://science.police.uk/news-and-events/news/)
