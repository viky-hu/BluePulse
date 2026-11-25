# 第一轮相关性收录基线

后续已进行真实 GEPA 搜索，当前选定候选训练精确率、召回率、F1 均为 95.24%，误推 1 篇、漏判 1 篇；最终测试仍封存，生产提示词未变。详见 [GEPA 优化记录](gepa-relevance-optimization-2026-11-24.md)。本页原始基线数字保持不变。

> 最新状态：38 篇训练集基线已全部完成。最终目录为 `backend/data/gepa-baseline-20261124-v2-direct2/`，结果见本文末尾“首轮完整结果”。下文连接受阻与重试过程保留追溯，不能作为当前进度。

> 最新状态：下文是初次诊断记录，后续已通过显式代理完成 Key 与模型验证，并尝试首篇生成；首次生成回执为 unknown，见文末更新。不能再将实际费用写作已确认的零。

2026-11-24，用户授权启动第一轮。目标是在 v2 训练集 38 篇上运行未经修改的生产 `PREFILTER`，经真实 `run_prefilter` 校验，比较新收录金标。测试集 10 篇不读取、不调用；不运行双评分、写作、翻译、归组或发布。

## 已准备的入口

本机 `backend/data/gepa-baseline-20261124-v2/run_baseline.py` 复用现有 `Steps`、`LiveAnalyzer` 和 `PaidGateway`。预设直接绑定用户指定的 `backend/.env`，模型为 `deepseek-flash`，不依赖缺失的业务库模型设置，也不写业务库。使用生产 temperature=0、600 输出 token 和非思考 JSON 参数。

先检查训练文件指纹；付费运行时冻结提示词全文／哈希、模型／参数、数据哈希和脚本身份。原始响应信封由既有回执机制写入隔离 `receipts.sqlite3`，按现有规则去除 reasoning 正文并脱敏；逐篇保存解析结果和服务端最终结果。结果未知或关键用量缺失时停止，不自动重发。UNKNOWN／错误也计入正例漏判分母。

请求上限 38 次，本轮按 5 元保守估算上限控制，属于原 50 元总实验预算。核对 [DeepSeek 官方人民币价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) 后，按高峰缓存未命中输入 2 元／百万 token、输出 8 元／百万 token 计算上界估算，不当作实际账户账单。发送前以序列化输入字节数及额外开销预留费用。首批计划 3 篇，确认正常再续跑剩余材料。

## 实际验证与阻塞

`test_editorial_steps.py`、`test_selection_evaluation.py` 共 51 项通过。只读模型列表预检在沙箱和获得网络权限后均未成功；进一步诊断发现，直连与读取环境代理的 HTTPX 请求均 ConnectTimeout，IPv4 curl 连接也超时。API 域名本机解析为 `198.18.1.70`；系统代理未启用，保留的代理地址为 `127.0.0.1:7897`，检查的常见代理端口未发现监听。未擅自修改 DNS、系统代理或启动代理软件。

截至本次交付，**没有发送付费生成请求，没有产生模型分类结果、回执数据库或评测指标**。不能把模型列表预检 false 解释为模型不存在：当前只能确认网络不可达。诊断结果保存于本机 `preflight-status.json`。

## 恢复步骤

恢复本机 DeepSeek API 连通性后，从仓库根目录执行：

```powershell
.\backend\.venv\Scripts\python.exe backend/data/gepa-baseline-20261124-v2/run_baseline.py --preflight
.\backend\.venv\Scripts\python.exe backend/data/gepa-baseline-20261124-v2/run_baseline.py --allow-paid --limit 3
```

确认前三篇的响应、回执和用量正常后，去掉 `--limit 3` 续跑；已完成记录跳过，仍共用 38 次累计上限及冻结 manifest。用户已授权该实验，不需要重新询问是否开展模型评测。最终应交付基线报告、逐条误推／漏判／降级原因及费用用量；目前只交付准备和阻塞事实。

## 后续连接复查与首篇尝试

用户说明官网及 Key 可用后，使用已配置本地代理 `http://127.0.0.1:7897` 显式连接，带鉴权的 `/models` 返回 HTTP 200，列表包含 `deepseek-flash`。由此确认 Key 与所选模型可用，原先直连超时不能用于否定凭据。评测 HTTPX client 随后显式绑定此代理，不改变系统代理设置。

执行 `--allow-paid --limit 3` 后，首篇 P001 的调用发生 `ConnectError`，由 `PaidGateway` 持久化为 unknown attempt，程序按策略停止。没有收到 HTTP 响应、模型正文或 token usage，也未自动重发。隔离 `receipts.sqlite3`、`evaluation.manifest.json`、`progress.json`、`baseline-report.json` 已保存。

当前为 1 次结果未知的生成尝试，0 篇成功判定。没有可解释的分类基线指标；无 token 上报产生的 0 元计算值不是已核实账单，实际计费未确认。已更新 `preflight-status.json` 区分“Key／模型可用”与“生成连接失败”。需稳定网络并核对未知回执，不能无条件重跑同一条或自动释放未知请求。

## 用户明确授权多次重试后的进展

用户再次要求“再试几次”后，连续两次只读连通性检查一次成功、一次超时。建立隔离 `gepa-baseline-20261124-v2-retry1/`，明确记录重试授权，保留原 unknown 回执不变。前三篇生成成功：P001 被判 PASS（人工 BLOCK，误推），P003 被判 PASS（正确），P004 被判 BLOCK（正确）。三份原始响应、最终校验和 usage 回执齐全，共 6,363 输入 token、228 输出 token，高峰未命中价格保守估算 0.01455 元。

继续时 P005 连接失败为 unknown；再按同一明确重试要求建立 `gepa-baseline-20261124-v2-retry2/`，以 SQLite backup 保留历史账本，复制三篇成功进度防止重复调用。仅在新账本中审计释放待重试 P005 的 unknown 回执，注明用户授权及计费未核实；原目录不变。发送前为每条历史 unknown 额外预留 0.1 元估算预算，最多 40 次尝试，本重试轮保守估算上限 4 元。P005 的这次重试仍然发生连接错误，程序停止，没有自动循环重试。

跨三份账本按 receipt key 与 attempt number 去重，共 6 次生成尝试：3 次收到响应、3 次结果未知。当前 3 篇成功，1 篇连接失败待处理，34 篇未尝试；无完整首轮基线。未知请求没有 usage，不能把已有响应的 0.01455 元估算当作全部实际费用。实际扣费仍未确认。测试集从未调用。

当前诊断和部分结果以 retry2 目录的 `retry-summary.json`、`baseline-report.json` 为准；旧账本和报告仅供追溯。P005 的两次连接失败不能用作提示词语义错误。后续应先查明传输层连接错误并稳定连接，再继续；不能据这三篇汇报完整模型质量。

## 用户自行续跑入口

已提供 `backend/data/gepa-baseline-20261124-v2-retry2/resume_baseline.py`，不要另建输出目录或清空账本。`--status` 仅查本机进度，`--check` 只读鉴权模型列表，`--run` 续跑；存在 unknown 时必须显式加 `--retry-unknown`，表示接受上次计费未确认情况下再次尝试。当前 P005 属于这种情况。恢复入口会先检查网络，成功后备份进度和 SQLite，审计释放 unknown，再移除该条无结果进度；成功条目不删除。

从仓库根目录，PowerShell 示例：

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$runner = '.\backend\data\gepa-baseline-20261124-v2-retry2\resume_baseline.py'
& $py $runner --status
& $py $runner --check
& $py $runner --run --retry-unknown --limit 3
& $py $runner --run
```

前三个成功样本即使判断错了也跳过；本轮是测量当前提示词，不因错例反复调用。进度丢失但已收到回执时，既有网关会按请求身份重放非暂态响应，避免重新付费；不要删除 `receipts.sqlite3`、`progress.json`、`evaluation.manifest.json` 或更换冻结输入／提示词／模型配置。未知请求无完整输出不当作成功缓存。

代理固定为 `http://127.0.0.1:7897`。只开一个运行窗口；包装入口有互斥锁，异常中断可能遗留 `.resume.lock`，应确认没有仍运行进程后再处理，不反复启动多个副本。40 次累计尝试及本轮 4 元估算上限保持不自动提高，频繁连接失败可能先耗尽次数预算；遇到上限需审查回执与余量。报告的估算费用不代表未知请求的实际扣费。

已验证 `--status`、`--help`，以及 unknown 存在而未指定重试时，在网络和数据库变更前拒绝运行，进度／回执／冻结 manifest 哈希不变。添加此入口没有继续发送付费请求。

## Harness 对照后的传输诊断

用户报告 DeepSeek Harness 可正常使用后，进一步检查了本机配置与 HTTPX 传输阶段，未发送有效生成请求。`.env` 的官方 OpenAI 兼容地址与 `deepseek-flash` 模型符合官方文档；Key 已由鉴权模型列表和此前三次成功生成验证。Harness 官方默认使用 Anthropic 兼容接口，而本实验使用 Chat Completions，两者均为官方支持的接口，不能仅据接口不同判定配置错误。

此次 `diagnose_connection.py` 实测：

| 路径 | 请求 | 结果 |
| --- | --- | --- |
| 显式 HTTP 代理 127.0.0.1:7897 | GET /models | 200，模型存在，TLS 成功 |
| 同一代理与连接 | POST /chat/completions，空 JSON | 422，符合缺少模型及消息参数的预期；未请求内容生成 |
| HTTP 代理 127.0.0.1:7899 | GET／POST | TCP 连接拒绝 WinError 10061，不可用 |
| 不显式设代理 | GET /models | 200，TLS 成功 |

本机 Clash Verge 配置声明 mixed-port 7897、TUN 开启、系统代理关闭；这些配置字段不能单独替代运行状态。本次直连已可达，和先前直连超时不同。原生产 HTTPX client 使用 `trust_env=False`，后来实验临时固定 7897 端口；Harness 的进程、环境与传输实现独立，成功不能证明每次 Python 请求采用相同路径。官方 Harness 代理文档也区分系统代理、环境代理与 TUN。

因此收敛结论：凭据、模型与官方 API 路径已证明可用；当前没有证据表明正文 JSON 参数或模型名导致连接失败，也没有证书失败证据。先前只记 ConnectError／ConnectTimeout，缺少原因链，不能断言精确根因为代理节点不稳。后续应配置化并固定传输路径、保留失败阶段和完整脱敏异常链，而非盲目更换 Key、关闭 TLS 校验或把 UNKNOWN 当作提示词错误。冻结评测 manifest 中含传输配置，改变路径时需显式记录新配置，不能偷偷改写已冻结 runner。

诊断脚本和 `connection-diagnosis.json` 位于 retry2 本机目录，本轮未继续发送付费生成请求。参考：[DeepSeek 首次 API 调用](https://api-docs.deepseek.com/guides/harness)、[Harness 网络代理文档](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/network-proxy.md)。

## 首轮完整结果

用户要求继续跑后，复查得到明确传输证据：7897 显式代理的 HTTP CONNECT 已成功，但随后 `proxy.start_tls` 发生 `SSL: UNEXPECTED_EOF_WHILE_READING` 或握手超时；同次检查不显式指定代理的路径返回 HTTP 200。切换为无显式代理仍曾在预检时超时，因此不能把一次可达当作永久稳定。

最终版本 `gepa-baseline-20261124-v2-direct2` 保留旧账本与三篇成功进度，采用无显式代理、同一 HTTPX client 内免费模型列表预热后直接复用连接、`HTTPTransport(retries=2)` 有限重试 ConnectError／ConnectTimeout。HTTPX 官方只将这种重试用于建连异常，读写或响应结果未知不自动重发，见[传输文档](https://www.python-httpx.org/advanced/transports/)。未知 P005 按用户明确授权审计释放并保留备份。此次顺利完成剩余 35 篇；未更换模型、提示词、输入或服务端校验，也未更改系统 DNS／代理／TLS 校验。

最终 manifest 记录无显式代理、建连重试 2 次、连接复用、累计尝试上限 44 次、本轮 4 元保守估算上限及 50 元总实验预算。旧目录不覆盖。连接配置与脚本哈希变化均另立版本，不改写旧冻结身份。

| 指标 | 结果 |
| --- | ---: |
| 完成训练案例 | 38／38 |
| 人工应收录 | 21 |
| 人工不收录 | 17 |
| 正确放行 TP | 20 |
| 误放行 FP | 9 |
| 正确拦截 | 8 |
| 应收录但未放行 | 1，服务端降级 UNKNOWN |
| 最终 PASS 精确率 | 68.97% |
| 最终 PASS 召回率 | 95.24% |
| 最终 PASS F1 | 80.00% |

模型原始输出对 21 篇正例均为 PASS，但对 17 篇负例有 9 篇 PASS，原始精确率 70%、召回率 100%。P015 的引用未逐字保留原文 `“ AI 接警员”` 中的空格，原始 PASS 被真实服务端出处校验降为 UNKNOWN；这是引文生成／校验问题，不是模型将文章语义判为无关。保留原校验，不用删除空格的宽松规则掩盖失败。

| 错例 | 新人工判断 | 最终判定 | 问题 |
| --- | --- | --- | --- |
| P001 | 不收录 | PASS | 手机犯罪行动总结与常规核验建议 |
| P010 | 不收录 | PASS | 综合巡防稿中的零散平台运用 |
| P011 | 不收录 | PASS | 仅规模／覆盖，没有具体技术功能 |
| P012 | 不收录 | PASS | DNA 参考样本，超出领域 |
| P022 | 不收录 | PASS | 训练总结与 DNA 线索，超出领域 |
| P025 | 不收录 | PASS | 网络安全活动与竞赛场景 |
| P031 | 不收录 | PASS | 线上联合执法行动，未交代具体技术 |
| P113 | 不收录 | PASS | 刊物导读与技术名称 |
| P118 | 不收录 | PASS | 激光光片科普，非目标计算机技术内容 |
| P015 | 收录 | UNKNOWN | 引文不完全符合原文，服务端降级 |

按语言：英文 29 篇，TP 16／FP 7／正确拦截 6，精确率 69.57%、召回率 100%；中文 9 篇，TP 4／FP 2／正确拦截 2／UNKNOWN 1，精确率 66.67%、召回率 80%。分层样本量很小，不推断稳定总体质量。

38 份收到响应的调用共上报 59,593 输入 token、3,604 输出 token，总 63,197 token；按官方高峰、输入全部未命中价格估算上界约 0.148018 元。跨各目录按 receipt key／attempt number 去重，共 41 次生成尝试，其中 38 次收到响应、3 次历史结果未知；未知请求没有 usage，计费未核实，不能把 0.148018 元当作所有尝试的最终账单。最终主账本含 40 次尝试（38 received、2 unknown），另有最初 P001 的 1 次 unknown 保留在原目录。

### 最终产物与验证

最终目录 `backend/data/gepa-baseline-20261124-v2-direct2/`：

- `baseline-summary.json`：本轮指标、误推 ID、总用量与跨目录尝试统计。
- `baseline-report.json`：38 篇完整原始解析输出、元数据、最终校验结果和分语言指标。
- `errors.csv`、`errors.json`：9 篇误推与 1 篇 UNKNOWN；CSV 含中文标题、错误类型、理由和引文。
- `receipts.sqlite3`：隔离原始响应回执，仅 `paid_receipts`／`paid_attempts` 两表。
- `progress.json`、`evaluation.manifest.json`、`prompt-baseline.txt`、`artifact-checksums.json`：进度、冻结身份、原提示词及输出哈希。
- `resume_baseline.py`、`run_baseline.py`：当前恢复入口与执行入口；对齐之前给用户的 retry2 命令已不是最新入口。

验证覆盖 38 篇唯一训练案例全部 complete、原前三篇结果逐字段不变、最终所有 receipt 状态 received、仅 prefilter 请求、无业务表、测试集文件哈希未变。未调用测试样本，未运行 GEPA，未修改生产提示词。

结论是旧提示词与新收录口径存在明显差距：召回较高，但将通用警务、领域之外和信息不足的内容放行。下一步在训练集内做分组验证和 GEPA 候选比较，优先降低这 9 类误推，同时修复严格连续引文生成；最终测试仍封存。
