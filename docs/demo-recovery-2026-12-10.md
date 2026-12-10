# 12 月 10 日本机演示恢复

主线已快进拉取至 `821da7d`；已阅读 12-09、12-10 对账交接及 12-03 精选审计。用户将本轮限制为约 25 分钟，省略类型检查及生产构建。没有制作虚构论文、改高模型评分或伪造公众号来源。

## 已交付及实际验证

- 新增 `period_issues` 迁移、北京时间 ISO 周/月自然周期生成、6 个只读接口，以及 `cli report-range`。只采用真实、当前允许公开、当前修订已研判的材料，按原站发布日期归档；没有稿件的期数不创建空壳。
- Worker 每半小时的刊物维护会编排上一完整周/月；周一 10:00、每月首日 10:30 后可出上一刊。历史补刊独立命令，不把历史稿全塞到发现日。当前周期显式为持续更新刊。
- 本机已生成 W40–W50 共 11 期周报、2026-10/11/12 共 3 期月报。模型总述通过持久化 PaidGateway 生成，保留真实回执；若引用或当前权限改变，读取时不再展示旧总述，改用基于当前引用的规则总述。自动维护只负责编排，新增 AI 总述目前由定向脚本生成。
- 真实前端代理逐期请求与 `_data.ts` 的实际 DTO 校验通过：14 期详情、14 组导航、2 个 latest-page。证据 `backend/data/demo-api-verification.json`。首页 6 个真实精选席位。
- 修复历史稿归组早退及发布 fresh-only 门禁；保留首次发现与原站日期，`selected_at` 记录本次实际确认时间。精选时间线取消 30 天过滤；首页六席从真实已确认的最近 120 天事件中取，仍保留原日期。
- 补城市 T1 默认 60 分，保留管理员修改。没有为凑数调低 T2 76 分。
- 数值校验支持万/亿、K/M/B、thousand/million/billion 等价；外币核对币种与金额。补否定部署前缀。人工 relevant=true 可触发完整独立双评分，保留原 BLOCK 回执与人工复核记录。
- 修复 IT 之家首次导入按频道分别限额、列表秒精度、审计微秒差异；审计抓取目录覆盖注册表并补三个入口；SQLite 健康只读连接超时改为 10 秒。
- 定向恢复新增模型尝试截至核对为 46 次，均 received；按峰时非缓存保护价格估计 0.080120 元，非供应商账单。本轮总费用保护上限 1 元；运行窗口与任务证据见 `backend/data/demo-recovery-20261210.json`。旧 Worker 的其他调用不计作本轮调用。
- 每次执行前均 cli backup；例如 `backend/data/backups/bluepulse-20261210T063952306520Z.sqlite3`。
- 聚焦回归 75 项、采集/审计等 42 项通过（有重叠）；新增刊物与历史/人工复核专项共 11 项通过。未跑类型检查、lint、生产构建或视觉浏览器矩阵。

## 演示入口与启动

当前通过项目启动器运行 dev 模式，采集、模型与翻译均暂停，避免继续扣费。

```powershell
$env:BLUEPULSE_COLLECT_ENABLED='0'
$env:BLUEPULSE_MODEL_CALLS_ENABLED='0'
$env:BLUEPULSE_TRANSLATION_ENABLED='0'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-pulse.ps1 -Mode dev
```

已运行而配置不同时，先用同脚本 `-Mode stop` 停止。阅读入口：`http://127.0.0.1:3000/`、`/weekly`、`/monthly`。

手动补刊（项目根目录执行，无 `--execute` 为计划）：

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m bluepulse_backend.cli report-range --from-date 2026-10-01 --through-date 2026-12-10 --include-current --refresh --execute
Pop-Location
```

`scripts/prepare-demo.py --execute` 是本轮限定窗口的定向恢复/真实模型总述脚本，执行前必须停 Worker，复用同一预算窗口；不是新的全量采集器。`scripts/verify-demo.py` 只读保存真实代理响应；随后 `node --experimental-strip-types scripts/verify-report-contract.mjs` 运行实际前端校验器。

## 尚未完成的范围

- 没有完成所有 17 源从 10-01 至今的逐篇全归档补抓、模型研判与外文全文翻译；本轮优先使用已落库真实稿，未宣称覆盖完整。
- 未做 T2 实际样本校准、Biometric/StateScoop/SPF 扩展入口研究或 IT 之家全文授权变更。
- 交接中的 `9c423ac2`、`f67afe48` 不存在于本机数据库，不能把另一台机器的两篇恢复结果当成本机结果。数值等价例子的本地回归已通过。
- 定向恢复后仍有 5 篇写作校验失败，包括西澳人脸识别试验、英国人脸识别扩展、两篇 ICE 数据基础设施及 Pennsylvania kit tracking；没有绕过门禁发布。
- 南马来源已核实为南京市公安局官网 11-30 原文（`https://gaj.nanjing.gov.cn/jwdt/202611/t20261130_6051568.html`），对“智能体指令→方舱无人机→视频回传→联动处置”的明确应用证据留痕复核相关性。真实独立评分为 47/43，未伪造为高分论文，也未用笼统“微信公众号”替代出处。
- 没有推送、合并队友分支。AIHOT 本地快照 `D:/AIHOT` 不存在；本轮复用 Pulse 已落地的日报引用/公开投影和前端刊物契约，未宣称完成原快照源码复核。
