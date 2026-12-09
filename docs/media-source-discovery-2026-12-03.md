# 警务科技实战媒体信源与精准检索实践

核对日期：2026-12-03。范围：联网发现候选媒体、查阅栏目及代表稿件，并只读核对本机来源登记。未新增来源、未修改采集或模型规则、未推送。

## 一、当前 T1 / T2 全部网站

证据：只读查询 `backend/data/bluepulse.db` 的 `sources`，并核对 `backend/bluepulse_backend/source_collection.py`。数据库当前共 17 个来源入口、14 个网站；16 个入口启用。NIST 四个入口合并为一个网站计数。

| 分层 | 网站 | 已登记范围 | 启用状态 |
| --- | --- | --- | --- |
| T1 | [GOV.UK](https://www.gov.uk/) | Home Office 相关入口 | 启用 |
| T1 | [中国政府采购网](https://www.ccgp.gov.cn/) | 警务科技公告 | 停用 |
| T1 | [NIST](https://www.nist.gov/) | Public Safety、Forensic Science、Information Technology、Standards，四个入口 | 全部启用 |
| T1 | [HTX](https://www.htx.gov.sg/) | News | 启用 |
| T1 | [Police Science & Technology](https://science.police.uk/) | 已配置科学技术入口 | 启用 |
| T1 | [NPCC](https://news.npcc.police.uk/) | News | 启用 |
| T1 | [江苏省公安厅](https://gat.jiangsu.gov.cn/) | 警务动态 | 启用 |
| T1 | [南京市公安局](https://gaj.nanjing.gov.cn/) | 警务动态 | 启用 |
| T1 | [苏州市公安局](https://gonganju.suzhou.gov.cn/) | 警务动态 | 启用 |
| T1 | [Police Digital Service](https://pds.police.uk/) | 已配置新闻入口 | 启用 |
| T1 | [Europol](https://www.europol.europa.eu/) | Newsroom | 启用 |
| T1 | [Singapore Police Force](https://www.police.gov.sg/) | Police Life | 启用 |
| T2 | [Biometric Update](https://www.biometricupdate.com/) | Law Enforcement | 启用 |
| T2 | [StateScoop](https://statescoop.com/) | Law Enforcement Technology | 启用 |

T1 共 12 个网站 / 15 个入口，T2 共 2 个网站 / 2 个入口。代码中官方类型默认映射 T1、媒体类型映射 T2；这不是文章价值评级，也不代表 T1 的每篇稿件优于 T2。启用状态不证明当前抓取成功或时间窗完整覆盖；本次没有重新验收运行健康。表中链接是网站，登记范围才是现有采集边界。

## 二、新增媒体候选

优先级是本次研究建议，不是已写入系统的分层。候选均未包含于上述本机登记表。正文可访问只证明本次浏览结果，不证明自动采集、分页、增量覆盖或全文再分发许可已经通过。

### 优先核验接入

| 媒体 / 入口 | 适合补充的内容 | 已找到的实际证据 | 注意事项 |
| --- | --- | --- | --- |
| [Police1：Real Time Policing](https://www.police1.com/real-time-policing) | 实时情报中心、无人机先期响应、指挥协作及运行复盘 | [迈阿密海滩 RTCC 首年复盘](https://www.police1.com/real-time-policing/nrtcca-2026-quick-take-what-miami-beach-learned-in-its-first-year-operating-an-rtcc)，2026-08-27，正文可读；讨论人员培训、采购及效果记录 | 优先记者报道、警方实践者复盘；同站存在赞助案例，逐篇辨别 |
| [Government Technology：Public Safety](https://www.govtech.com/public-safety) | 警务系统落地、接处警、数据平台、成本及治理问题 | [亚利桑那警方使用智能转写](https://www.govtech.com/biz/how-arizona-police-use-smart-transcription-to-fight-crime)，2024-11-15，正文可读；有警局负责人采访及工作流程 | 此稿用于说明内容类型，不冒充近期新闻；栏目可见 2026 年更新。区分记者稿、转载、Voices 与赞助稿 |
| [Police Chief：Technology](https://www.policechiefmagazine.org/category/topics/technology/) | 技术选型、实施评估、组织流程和警务管理经验 | [Strategic Tech Procurement for Public Safety](https://www.policechiefmagazine.org/strategic-tech-procurement-public-safety/)，2026-04-08，正文可读 | IACP 专业刊物，适合深度知识供给；样稿属于方法文章，不是新部署新闻。Exposition 等产品栏目另行筛选 |
| [科技日报 / 中国科技网](https://www.stdaily.com/) | 国内技术创新、警用智能体、刑事技术及应用场景 | [公安系统科技创新实践报道](https://www.stdaily.com/web/gdxw/2026-08/26/content_570303.html)，2026-08-26，正文可读；包含 110 警用智能体与法医技术应用 | 综合科技媒体，应限警务场景；需求征集、计划指标不能当成已部署成果 |

### 内容优先、访问需补验

| 媒体 | 价值与样本 | 本次验证边界 |
| --- | --- | --- |
| 中国警察网 / 人民公安报 | 国内基层科技实战匹配度高。[丽水“全警研发、全警应用、众创孵化”](https://www.pazjw.gov.cn/duiwujianshe/duiwudongtai/202609/t20260912_31906212.shtml)，2026-09-12，涵盖自研 AI 应用机制 | 已读平安浙江网转载全文，页面明确署来源“人民公安报”；中国警察网直连未成功。需要找到可持续的原始栏目，不能把转载当作原站采集已通过 |
| 法治日报 / 法治网 | [番禺公安“1+N”人工智能体系](https://www.legaldaily.com.cn/index_article/content/2026-10/26/content_9479046.html)，2026-10-26，搜索索引含具体应用内容 | PC 与移动页面均在本次直接打开时失败，现有证据仅到搜索索引内容；部署、数量和效果声明还需阅读全文核验 |

### 专项补充及储备

| 媒体 / 入口 | 用途 | 限制 |
| --- | --- | --- |
| [Forensic Focus](https://www.forensicfocus.com/case-studies/) | 数字取证、电子证据处理和工具评测；案例栏目可见 2026 年新稿 | 案例列表多篇由厂商署名。优先 Articles、Research、Reviews，并核查作者利益关系；厂商成效数字须有额外证据 |
| [OFFICER：Technology](https://www.officer.com/command-hq/technology) | 警务装备、AI、指挥通信、采购争议 | 栏目可读但混有大量普通案件和现场视频，建议定向选原创技术文章及访谈，不直接整栏入池；转载需去重 |
| [Police Professional：Technology](https://policeprofessional.com/news-category/technology/) | 英国警务技术与机构实践储备 | 本次技术归档中可见旧稿及订阅入口，未验证稳定的近期全文供给；不能由此断定整个网站停更 |
| [CPS 中安网](https://www.cps.com.cn/) | 国内安防技术、警用装备线索储备 | 本次直连失败；产品宣传较多，后续先验证警方案例栏目及正文稳定性 |

建议先验证 Police1、GovTech、Police Chief、科技日报；国内同步解决中国警察网、法治网入口。Forensic Focus、OFFICER 作为专项补充。新增媒体应逐条确定 publisher_role 和来源类型，不直接把整个品牌视作独立证据来源。

## 三、提高精准度的成熟检索方法

### 1. 拆分概念，再扩充同义词

[Cochrane 检索方法手册第 4 章](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04)强调概念结构、同义词与缩写、查全率和查准率的平衡。这里借用其检索原则，以下警务词表是本项目的领域适配，不是该手册的警务专用标准。

| 概念 | 中文候选词 | 英文候选词 |
| --- | --- | --- |
| 业务主体 | 公安、警务、派出所、接处警、刑事技术 | police、law enforcement、sheriff、dispatch |
| 技术与场景 | 智能笔录、警用智能体、数字取证、无人机、情指行 | AI transcription、digital forensics、RTCC、RTIC、DFR、CAD、RMS |
| 实施证据 | 上线、部署、试点、应用、评估、复盘、实测 | deployed、pilot、evaluation、case study、lessons learned、operational |
| 结果与问题 | 效率、成本、误报、局限、停用、失败 | workload、cost、false positives、limitations、suspended |

同组词轮换或用检索引擎支持的 OR；不同概念组合搜索。先用“主体 + 场景”，再增加实施词提高精度；保留较宽的补查，避免把未使用上述词语的好稿排除。结果词不能全部作为必含条件，负面评估也有价值。

### 2. 小查询、多轮检索，限定真实栏目

[Google 官方检索说明](https://support.google.com/websearch/answer/2466433?hl=en)支持引号精确短语、`site:`、减号排除、`after:` / `before:` 和 `filetype:`。这些语法不能假定所有搜索工具均支持；下面为 Google 可用示例。

```text
site:police1.com/real-time-policing "lessons" after:2025-12-03
site:govtech.com police "transcription" after:2025-12-03
site:policechiefmagazine.org "technology" "evaluation"
site:stdaily.com 公安 智能体 应用 after:2025-12-03
site:legaldaily.com.cn 公安 人工智能 落地 after:2025-12-03
"police" "pilot" "evaluation" filetype:pdf
```

日期算子用于发现线索，不能替代原文发布日期；Google 文档将其描述为更新日期过滤。新闻实际发布日期、事件发生日期和页面更新时间要分开记录。减号仅在确认噪声后使用，例如 `-招聘`；不要全局排除“采购”，否则可能漏掉真实部署和验收报道。

### 3. 从好文章反查稳定信源

本次已通过“具体应用报道 → 媒体栏目 → 同类文章”发现候选。继续从文章中的警局名称、系统名、采访对象、评估报告标题反查警方原始公告或报告。转载的同一新闻不能计为多个独立证据。搜索发现不到不等于原站没有发布，覆盖验收仍须查列表、归档和分页。

### 4. 检索命中后按证据筛选

建议每篇候选记录：发布单位、原始 URL、日期及精度、业务问题、技术增量、实施阶段、可核证据、效果声明来源、限制、作者 / 赞助关系、原始报道或转载。

优先保留“具体机构 + 明确业务场景 + 技术机制或实质变化 + 可追溯证据”的文章。仅有 AI、智慧警务等词语，或只介绍产品参数、签约、参观、常规维保，不足以认定为实战创新。计划、试点、正式部署和效果评估分别标注；不要求每篇必须有量化指标，也不把自报指标当作独立验证。

### 5. 用小样本度量改进

建议每类查询抽取前 20 条并去除完全重复后标注：相关且有实质内容、相关但宣传性强、不相关。记录 Precision@20、重复率、有效新域名数和有正文可核的比例。单列未成功读取正文的结果，不自动算作无价值。

以一批已确认好稿检查能否重新找到，作为漏检诊断；它不能代表全网真实召回率。对比修改前后的结果才能声称精准度提高。本次未做正式对照实验，不给出虚构提升百分比。抽样评价用于改善检索策略，不意味着以后每篇达分新闻都必须人工审核。

### 6. 站内搜索是另一层工作

若后续优化 Pulse 已入库新闻的检索，可评估“关键词 BM25 + 语义检索 → RRF 合并 → 对候选重排”。这是 [Elastic 官方混合检索](https://www.elastic.co/docs/solutions/search/hybrid-search)和[排序 / 重排文档](https://www.elastic.co/docs/solutions/search/ranking)提供的成熟实现思路。

它与本次联网寻找新信源分属不同环节；没有运行本地检索评测前，不声称它必然优于当前系统，也不为本次调研引入新基础设施。

## 四、接入验收依赖

向后端移交时，应验证具体入口、日期提取、正文、分页 / 增量覆盖、转载去重、来源角色及许可，再用实质创新样本和宣传 / 常规采购反例检验研判。媒体可读、HTTP 成功、采集任务完成、模型成功和公开 / 精选是不同证据，不可合并为“全链路已通过”。

本轮交付为候选信源与可执行检索方法；未修改后端、数据库登记、分层或推送策略。
