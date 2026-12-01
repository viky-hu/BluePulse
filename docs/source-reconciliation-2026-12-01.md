# 12 月 1 日 16 个信源对账

北京时间 2026 年 11 月 27 日 00:00 至 12 月 1 日 20:35:05。事故子窗口截至 12 月 1 日 15:35:34。表内数量按每源规范 URL 去重，首发与原有文章更新分开。列表数字来自本次留存的原站响应，覆盖判断同时使用原站日期、分页证据及 Worker 窗口记录。[后端复现与本机操作](backend-feedback-collection-recovery-2026-12-01.md)

| 信源 | 原站查见 | 确认在截止前 | 库内／当前评审 | 公开／精选 | 原站证据与剩余缺口 |
| --- | ---: | ---: | ---: | ---: | --- |
| GOV.UK Home Office | 9 | 9 | 9／9 | 0／0 | 搜索结果的 17 个正文入口用内容 API 核对，9 篇在窗口首发、8 篇此前首发。另有 3 条旧统计预告更新，其中 1 条已经取消，2 条有未来发布日期。[Home Office 新闻与通告](https://www.gov.uk/search/news-and-communications?organisations%5B%5D=home-office) |
| NIST Public Safety | 0 | 0 | 0／0 | 0／0 | 抓取 RSS 和 3 个官方主题首页，最新可见新闻 11 月 18 日。主题入口越过窗口边界，补充 RSS 为有限档案。[官方主题之一](https://www.nist.gov/news-events/news-updates/topic/249461) |
| NIST Forensic Science | 0 | 0 | 0／0 | 0／0 | RSS 和官方主题首页中最新可见新闻 10 月 8 日。主题入口越过窗口边界，补充 RSS 为有限档案。[官方主题](https://www.nist.gov/news-events/news-updates/topic/248616) |
| NIST Information Technology | 0 | 0 | 0／0 | 0／0 | RSS 和官方主题首页中最新可见新闻 11 月 19 日。主题入口越过窗口边界，补充 RSS 为有限档案。[官方主题](https://www.nist.gov/news-events/news-updates/topic/249421) |
| NIST Standards | 0 | 0 | 0／0 | 0／0 | 抓取 RSS 和 3 个官方主题首页，最新可见新闻 11 月 24 日。主题入口越过窗口边界，补充 RSS 为有限档案。[官方主题之一](https://www.nist.gov/news-events/news-updates/topic/249341) |
| HTX News | 1 | 1 | 1／1 | 0／0 | 官方新闻 API 本页最早到 10 月 20 日，Worker 首轮达到窗口边界。11 月 30 日稿已评审。[原站新闻](https://www.htx.gov.sg/whats-happening/all-news---events/all-news) |
| Police Science & Technology | 未确认 | 未确认 | 0／0 | 0／0 | 浏览器验证页、TLS 握手超时和非 XML sitemap 使本机覆盖无法证明。当前 0 候选是失败结果。[原站目录](https://science.police.uk/news-and-events/news/) |
| NPCC News | 1 | 1 | 1／1 | 0／0 | 原站详情只给 12 月 1 日，业务库 19:44 已收录，确认早于扩展截止。原站没有提供可核验时分。[原始报道](https://news.npcc.police.uk/releases/policing-responds-to-recommendations-from-angiolini-inquiry-on-tackling-violence-against-women-and-girls-in-public-spaces) |
| 江苏省公安厅警务动态 | 7 | 7 | 7／7 | 4／0 | 官方新闻页核到 11 月 27 日 5 篇和 12 月 1 日 2 篇，后两篇原文均标 17:22。4 篇停机前已公开，11 月 28 日刊引用。[官方栏目](https://gat.jiangsu.gov.cn/col/col6372/index.html) |
| Police Digital Service | 0 | 0 | 0／0 | 0／0 | 公开博客最新可见稿 11 月 23 日，日期约束后的官方 REST 列表为空。[公开博客](https://pds.police.uk/welcome/blog/) |
| Biometric Update Law Enforcement | 2 | 2 | 2／2 | 0／0 | 执法栏目列表和 RSS 中有两篇在窗，两篇均入库并被模型拦下。[执法栏目 RSS](https://www.biometricupdate.com/biometric-news/law-enforcement/feed) |
| StateScoop Law Enforcement Technology | 0 | 0 | 0／0 | 0／0 | 执法标签 REST 最近一篇为美东 10 月 14 日。辅助标签也早于窗口。[官方执法标签 REST](https://statescoop.com/wp-json/wp/v2/posts?tags=14&per_page=20&_fields=link,date,date_gmt,title) |
| Europol Newsroom | 1 | 1 | 1／1 | 0／0 | 官方新闻室两页和 RSS 对照，12 月 1 日 1 篇在窗，已在 19:44 入库并评审。常驻新闻室入口枚举稿件，RSS 辅助模式另有主题筛选。[官方新闻室](https://www.europol.europa.eu/media-press/newsroom) |
| SPF Police Life | 6 | 4 | 4／4 | 0／0 | 4 篇可确认的旧稿由现有队列补齐。另 2 篇仅知 12 月 1 日，无法核定在 20:35:05 前已发布。全量归档禁止机器人读取，公开首页只证明样本。[公开首页](https://www.police.gov.sg/Media-Hub/Police-Life) |
| 南京市公安局警务动态 | 2 | 2 | 2／2 | 0／0 | 11 月 30 日两篇均在 20:10 首次采集后入库。首轮报告 `first_import_limit`，本窗官网首页实际新稿已逐条对上。启动注册与历史清单路径仍有代码缺口。[官方栏目](https://gaj.nanjing.gov.cn/jwdt/) |
| 苏州市公安局警务动态 | 0 | 0 | 0／0 | 0／0 | 已登记栏目首页最新为 11 月 25 日，范围越过窗口。市政府转载属于其他官网栏目。苏州公安采集器首轮仍记录 `first_import_limit`。启动注册与历史清单路径有同样的代码缺口。[公安局已登记栏目](https://gonganju.suzhou.gov.cn/gaj/jwdt/nav_list.shtml) |
| 合计 | 29 | 27 | 27／27 | 4／0 | 该数量是逐篇可证实结果。Police Science 和 Police Life 全量覆盖仍未闭合。 |

## 本次回补的 4 篇

四篇使用现有官方证据回补命令提交，均已取得原文全文、保留原站日期并完成当前修订初筛。首次发出的 4 个请求均返回 HTTP 200。模型拒收理由摘记如下。

| 原站日期 | 原文 | 当前初筛和公开状态 |
| --- | --- | --- |
| 11 月 27 日 | [National SaferSG Awards Ceremony 2026](https://www.police.gov.sg/media-hub/police-life/2026/11/national-safersg-awards-ceremony-2026--celebrating-our-partners-in-keeping-singapore-safe) | `BLOCK`，社区和志愿服务表彰。未公开。 |
| 11 月 30 日 | [Faces of SPF: UAV Officer SI Maisurah Binte Md Rahim](https://www.police.gov.sg/media-hub/police-life/2026/11/faces-of-spf--uav-officer-si-maisurah-binte-md-rahim) | `BLOCK`，模型判断以人物和培训介绍为主，热成像等能力的技术展开不足。未公开。 |
| 11 月 30 日 | [Crimewatch at 40](https://www.police.gov.sg/media-hub/police-life/2026/11/crimewatch-at-40) | `BLOCK`，电视节目历史和宣传回顾。未公开。 |
| 11 月 30 日 | [No Room for Vice](https://www.police.gov.sg/media-hub/police-life/2026/11/no-room-for-vice) | `BLOCK`，行动叙述缺可迁移技术信息。未公开。 |

## 仍未闭合

- **两篇边界稿。** 12 月 1 日的两份 Police Life 详情均只有日级发布日期。实际抓取时已可阅读，固定截止前的时分无法独立核实，现有历史清单的完整自然日规则阻止入队。[Beyond Our Shores](https://www.police.gov.sg/media-hub/police-life/2026/12/beyond-our-shores--my-voyage-aboard-itsukushima-2026) · [Keeping Youths Away from Gangs](https://www.police.gov.sg/media-hub/police-life/2026/12/keeping-youths-away-from-gangs)
- **Police Life 全量归档。** 本机跨停机前后的窗口缺少完整枚举证据。公开首页可验证上述条目，也可能遗漏已经从首页换下的稿件。[公开首页](https://www.police.gov.sg/Media-Hub/Police-Life)
- **Police Science。** 本地原站交互无法确认该区间有无新稿。新闻页和 sitemap 的原始响应已保留。现有 Worker 维持退避计划。[原站新闻](https://science.police.uk/news-and-events/news/)
