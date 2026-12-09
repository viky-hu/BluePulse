# IT之家：人工智能与具身智能

用户于2026-12-09明确选择“人工智能＋具身智能”，新增一个媒体信源 `ithome-ai-embodied`、两个独立采集入口。此前两天试跑保持暂停，不启动Worker、不调用模型。

## 官方入口与实际访问

- 人工智能：[https://next.ithome.com/ai](https://next.ithome.com/ai)
- 具身智能：[https://next.ithome.com/ei](https://next.ithome.com/ei)
- IT之家首页有官方全站RSS链接，但它不等同于上述两个频道的独立RSS，本轮没有用全站RSS替代频道范围，也没有依赖第三方RSSHub。
- 本机用项目User-Agent读取两个域名的robots、两个频道及各一篇公开原文，全部HTTP 200。频道原始HTML各有30张文章卡片；人工智能页面样本约覆盖12月8日晚至12月9日晚，具身智能约覆盖12月1日至12月9日，实际范围随更新变化。
- 官网“加载更多”为 `/category/domainpage?domain=next&subdomain=...&ot=...`，两个站点robots禁止带查询参数的路径。因此本轮不请求这个接口；频道页是有限快照，不宣称完整历史覆盖。Worker只有在公开卡片的原始日期能覆盖当前窗口时才可报告该窗口完成，否则保留partial。
- 站点对GPTBot、ChatGPT-User等另有规则。本项目沿用原有 `BluePulseResearch/0.1` 采集身份，不伪装浏览器或更换身份绕过限制；robots检查继续是每个主机独立的前置步骤。

证据在忽略目录 `backend/data/ithome-source-check-20261209/`：包括robots、频道和详情原始响应及 `evidence.json` 中的URL、HTTP状态、SHA-256。证据不作为公开文章发布。

## 实现与业务行为

原始实现依据为上述官方HTML与本站已使用的采集框架。本机没有 `D:/AIHOT` 源码快照；本轮复用Pulse现有 `BoundedHTTP`、`SourcePageReader`、`Candidate`、Worker列表／正文独立队列、材料身份／修订去重和付费网关，没有新增或重新搬运AIHOT源码。

- `ithome_source.py` 按真实DOM读取 `#list .bl .c`、原始 `data-ot`、标题和摘要；两个频道共用文章URL身份。预览交错选择两频道样本；常驻采集各有独立入口检查点，不使用标题关键词先行丢稿。
- 列表和详情日期均转换成UTC；详情读取 `pubtime_baidu` 的北京时间，保留相应原站自然日。缺少可信时间不自行使用抓取时间补造。
- 正文仅取 `#paragraph.post_content`，排除脚本、广告、相关文章、分享和页尾；要求正文容器完整闭合，避免把截断响应当成可评审全文。不会拉取图片或执行页面脚本。
- 频道域名只允许 `next.ithome.com`；文章只接受 `https://www.ithome.com/<数字>/<三位>/<三位>.htm`，拒绝站外地址、查询参数、片段及非HTTPS。
- robots原始响应使用CRCRLF换行，已在共享reader中归一化，防止空行将User-Agent与Disallow错误分组。不会以robots解析瑕疵放行被禁止的URL。
- 首次导入仍沿用每源30个身份的共享上限（不是每频道30个）。两频道首轮历史分布可能不均；后续常驻调度按两个入口各自覆盖窗口继续发现新稿。此限制不视作已经补齐全部历史。

## 注册和公开策略

- 启动注册表现在有17个启用来源；中国政府采购网继续停用。IT之家为国内、中文媒体源，T2默认门槛76。
- 仅该新信源应用独立的一次性策略 `local-live-ithome-channels-v1`：启用标题／摘要公开资格并填入T2门槛；保留管理员明确设置。不把频道文章直接判为相关或精选，仍须完成现有初筛和后续流程。
- 不自动授予站内全文、图片媒体或站外全文再分发许可；解析到正文用于编辑研判，不等于允许公开转载全文。既有来源许可策略不扩大到这个新媒体源。
- 当前业务库只新增信源配置，不将验证样本直接写成业务文章，不恢复已暂停的试跑。既有试跑指纹与入口清单已经变化，后续如需试跑应明确开启新的验证阶段，不能将本轮改动混作原试跑无变更续跑。

## 验证

- 98项相关离线测试通过，包含频道范围、UTC日期、两个入口、跨频道URL去重、广告／相关文章清理、robots拒绝、CRCRLF规则、非法URL、缺日期和未闭合正文、无付费调用、启动默认策略及管理员设置保留。
- 正式CLI只读验证：`python -m bluepulse_backend.source_collection --source ithome-ai-embodied --mode preview --max-items 2 --execute`，两篇均提取到全文，0篇详情失败；没有模型调用或业务文章写入。
- 当前本机业务库已备份并登记新源：enabled=true、T2、76分、excerpt_allowed=true，全文／媒体／全文再分发均false。登记前后均为404篇材料、701次历史付费尝试，试跑清单仍为paused；记录见证据目录 `registration.json`。
- 最后适配诊断字段后，35项聚焦测试再次通过；lint、生产构建与diff检查通过。
- 未验收：新信源的持续运行、实际警务相关性通过率、公开稿和精选产出、全量历史覆盖。
