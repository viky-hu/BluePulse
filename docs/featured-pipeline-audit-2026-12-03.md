# 精选规则与本机链路核验（2026-12-03）

核验时间：北京时间 2026-12-03 20:45—20:52。分支 `main`，开工时工作区干净。只读检查正式业务库、实际 HTTP 接口和真实浏览器；没有修改后端源码、配置、门槛或正式业务数据，没有主动采集或付费调用。测试仅使用隔离库和模拟 HTTP。

## 结论

站内精选读取和阅读链路可用：FastAPI 和 Next 同源代理都返回一篇真实精选；独立浏览器打开首页看到该卡片并成功进入正文。当前库唯一确认精选由人工复核、补评分并明确指定入选，不能作为无人干预的自动精选成功样本。南京、苏州自动精选门槛为空，历史补稿与综合稿另有实际阻断条件。尚不能宣布全部信源的自动精选链路完整验收。

## 当前规则：原始机制 → Pulse 实现

AIHOT 原始门槛与双评分机制见 `D:/AIHOT/industry/selection.ts`。Pulse 保留双独立评分、来源分级门槛、归组确认与当前公开政策，并使用警务领域预筛、结构化及写作提示词。当前行为以以下实际源码为准，不以研究文档中的历史状态替代：

1. 正文须为 `full_text` 且至少有 300 个非空白字符，方具备自动公开资格。新闻必须有有效原文链接、中文摘要、相关分类，来源允许摘录且参与方式为 `editorial`，稿件未撤回且不是重复材料。
2. 当前 `relevance-prefilter-v9.txt` 要求警务、公共安全或有明确迁移用途的消防应急计算机／数字／智能技术有实质内容：具体方法、机制、应用过程或研究发现。普通案件、一般政务宣传、常规采购扩容、仅列技术名称等拒收。PASS 必须有连续原文证据。当前 `editorial.analyze` 对 BLOCK **及 UNKNOWN 都停止后续评分**；研究中旧有的 UNKNOWN 继续并非当前实现。
3. PASS 后进行结构化和两次独立五轴评分。五轴为实质影响、新颖性、证据强度、读者关联、可用性；每轴 0—10，按内部内容类型加权为 0—100。内部类型不是前端分类。两次之和至少达到门槛的两倍才是自动候选，显示分数为平均向下取整；不要求每次都独立过线。
4. 默认门槛沿用 AIHOT：T1 60、T1_5 65、T2 76。实际执行来源库中的 `selection_threshold`；为空就不能自动成为候选。人工明确选中可以覆盖门槛，但仍须当前修订有两次评分及公开资格。
5. 评分达标不等于确认精选。归组须完成且允许入选，当前修订须与研判一致、已达到释放时间、`timeline_kind=fresh`，并写入 `selected_at`。综合稿通常不作为单个新事实入选，历史和补抓分类被提前跳过。明确时间稿首次发现距发布时间超过 48 小时判 historical；仅日期稿另按 `publication_clock` 判断。fresh 是材料时间身份，不是已入选后每过 48 小时自动撤下。
6. 精选时间线按事实组选择代表，读取近 30 天；封面另有近 7 天最多六槽的确认精选编排。两者与全部动态不同，候选或普通公开稿不会自动补成精选。

源码：`backend/bluepulse_backend/{editorial.py,live_model.py,selection_scoring.py,publication.py,grouping.py,material_identity.py,api.py,fact_grouping.py,worker.py,source_permissions.py,admin_operations.py}`。

## 本机真实证据

正式库：`backend/data/bluepulse.db`，使用 SQLite `mode=ro` 和 `PRAGMA query_only=ON` 查询，包含 WAL 已提交数据。

| 项目 | 核验结果 |
| --- | --- |
| 评分达到自动门槛 | 12 篇，均公开且归组 complete，但 selected_at 为空 |
| 上述 12 篇未确认原因 | 10 篇 historical；另 2 篇 fresh/composite、grouping_value=false |
| 唯一确认精选 | `02baef8e-5693-402c-b2bf-3655e9f789d9`，南京公安用自研模型辅助马拉松安保方案 |
| 该稿评分 | 当前修订 2，真实回执 score:1／score:2 received；审计最终保存 [63,66]，显示 64 |
| 该稿人工记录 | 原预筛 BLOCK，人工 relevant=true；`content.manual_score` 后，2026-12-01 21:57:09 明确 `content.override` selected=true；21:57:11 写入 selected_at |
| 该稿当前状态 | public=true，fresh，grouping_status=complete，grouping_value=true；selection_status=uncalibrated，来源门槛仍为空 |
| 南京、苏州 | 均为 T1、已启用、允许摘录，但 selection_threshold=NULL，故无自动候选资格 |
| 当前校准 | admin_evaluations 为 0；README 中 120 条人工标注校准尚未完成，不能把 60／65／76 称为已校准的警务生产门槛 |

本机 HTTP 实测：

- `GET http://127.0.0.1:8000/api/v1/health/ready` → 200 ready。
- `GET http://127.0.0.1:8000/api/v1/site/timeline` → 200，一张卡片，为上述 UUID、selected=true。
- `GET http://127.0.0.1:3000/api/bluepulse/site/timeline` → 200，返回同一真实卡片。
- 独立 Chromium，1360×900、reduced motion：首页 `data-featured-status=ready`，上述标题可见，点击后进入对应 `/articles/:id`，正文标题可见，无 pageerror。本次仅验阅读链路，未做视觉变更或完整响应式验收。

最初沙箱内本机 HTTP 被套接字权限阻止，不能据此认定服务故障；获准只读访问后上述接口均正常。

## 当前测试与交接

`python -m pytest tests/test_editorial_steps.py tests/test_semantic_grouping.py -q -p no:cacheprovider`：38 passed。

单独重跑 `test_pipeline_worker.py::test_worker_collects_analyzes_groups_and_translates_through_receipts[direct-high]`：1 failed，断言未成为精选。隔离库显示 collect/extract done、analyze failed/invalid_prefilter。

失败原因已定位到测试模拟器：它用 `"{label,relevance,reason,evidence}" in prompt` 识别预筛步骤，当前 v9 提示词不含这一原样字符串，测试误返回写作 JSON，导致 invalid_prefilter。这是现有回归用例与生产提示词失配；不能据此宣称生产自动链路必然故障，也不能将该用例记为通过。完整三文件测试曾中断，本报告只引用上述两个完整命令的结果。

隔离失败证据保存在本机忽略目录 `backend/data/featured-audit-2026-12-03-test/test_worker_collects_analyzes_0/worker.db`，仅测试假资料和假凭据，不是业务成果。

交给后端队友的验收条件：

1. 核对新增信源的门槛初始化：保留管理员明确决定，验证南京、苏州应当自动参与精选时的来源登记和版本化默认策略。正式库和新库均需检查，不能单靠重启假定补齐。
2. 修正自动链路测试的模拟响应识别，覆盖当前生产提示词，并重新通过采集→正文→预筛→双评分→归组→确认精选→API 的正向与拒收用例；不得放宽生产判断只为通过测试。
3. 采用未人工强制 relevant/selected 的真实新稿，证明当前修订各步骤的实际回执、自动 selected_at、站内接口和页面展示一致，作为完整自动成功样本。
4. 历史补稿、综合稿及人工纠正后补评分的行为沿用 12 月 1 日交接中的具体业务验收条件，由队友与用户确认，前端本次不改规则。
5. 完成人工标注和独立留出集评测，分别验证预筛误拒、精选质量和门槛；功能可运行不等于编辑质量已通过。

当前“推送”已核实到站内精选展示。没有在 Pulse 后端发现完整的站外通知目标、投递回执和恢复实现；不可将网站展示称为微信／邮件／群消息推送成功。外部投递不在本轮验收范围。

相关历史交接：[12 月 1 日采集与研判反馈](backend-feedback-collection-recovery-2026-12-01.md)。该文反映其成文时的本机状态；南京稿之后的真实评分与人工入选以本报告当前库和审计结果为准。
