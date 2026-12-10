# Blue Pulse 后端运行手册

2026-12-10：新增[12月1日至10日手动重采入口](../docs/recollect-december-window-2026-12-10.md)。在根目录执行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\recollect-news.ps1 -Execute`；默认总保护预算10元、关闭全文翻译，按现有裁决复用及内容修订处理，结束后以采集／模型关闭的配置启动展示。未执行真实重跑，不保证原站全量覆盖。

2026-12-09：新增[IT之家人工智能／具身智能信源](../docs/source-collection-ithome-2026-12-09.md)，同一媒体源的两个官方频道，共享去重，默认T2＝76及标题摘要资格，不开启全文转载。频道“加载更多”受robots限制，只对公开快照报告可证实覆盖；已通过两篇真实只读提取，试跑仍暂停。

2026-12-01：新增[两天试跑入口与费用保护](../docs/collection-two-day-trial-2026-12-01.md)，默认48小时、禁用全文翻译，每滚动24小时10元、整轮20元的本地峰值保护预算。它与普通 `Pulse.bat` 默认配置不同；只有试跑入口启用金额保护。试跑已按用户要求暂停，未完成连续48小时验收。

## 2026-11-29：新预筛正式接入与20篇真实试跑

生产 `editorial.PREFILTER` 已加载包内 `prompts/relevance-prefilter-v9.txt`，与冻结1433字符候选完全一致，哈希为 `5f542b7b0c11214015b0cb9cd87d8ebc7cb57467cd0ce82cfdca41bd07f32a83`；包数据配置确保安装时带上文本。输出契约和原文证据校验未放宽。

中国政府采购网 `ccgp-policing-tech` 的内置配置已停用；初始化会关闭既有库中的该源并写审计，适配器构建及worker旧任务也阻止继续访问。保留历史材料，不自动删除或撤回历史稿。现有14个内置来源保持可用，权限初始化跳过停用来源。

本机从其余来源限量获取正文，选择来自11个信源的20篇真实材料，在默认 `backend/data/bluepulse.db` 完成真实worker预筛、双评分/结构化/写作及归组：5篇PASS并公开，15篇BLOCK；20个分析任务及20个归组任务完成，无失败。拒收稿只保存判别，不为其生成公开分类摘要。实际40次模型调用全部received，沿用峰时未缓存口径估算0.172642元，平台实扣另核。采集时间在11月26日，处理及浏览器验收在11月29日；并非所有稿件均于当天发布，仍展示核实的原站日期。

4个NIST专题中信息技术/标准入口本次未返回候选，Biometric Update传输失败；这些未伪造成采集成功，最终20篇来自实际返回正文的11个来源。采购网未访问。默认业务库此前不存在，本轮初始化新库，旧chain-trial库保持原样；本机数据不会随Git自动同步。

API `http://127.0.0.1:8000`、前端 `http://127.0.0.1:3000/all` 已启动，浏览器确认5篇中文标题、导读及论文/法制/实战/产品分类，打开NIST INSIGHT详情可见中文导读、原文正文和来源链接。没有启动无界后台采集，也没有为凑首页席位强制精选。5个外文全文翻译任务保留pending，沿用本轮暂停全文翻译的约束，不影响中文标题和摘要。深层追溯仍是先前P109离线试例，不宣称已批量接入。

验证：正常本机环境下65项相关回归检查通过，覆盖生产提示词与冻结候选完全一致、采购网无网络访问并持久停用、原采集解析、发布权限和本机初始化。公开API返回恰好5篇带中文标题和摘要的文章，前端HTTP200，浏览器完成列表和详情验收。本轮实现、测试和验收记录随代码提交；本机数据库及调用回执不随Git同步。

本机过程文件在忽略目录 `backend/data/live-admission-20261126/`，包含抓取结果、20篇清单、逐篇判定/分类/摘要和用量报告。通过既有source适配器、pipeline持久化、Worker和公开读取策略完成，无mock或人工强制公开。原AIHOT源码目录本机缺失，本轮在Pulse真实实现上适配，未声称复核了不存在的快照。

## 2026-11-15：警务科技相关性复判

自动发布使用有原文证据的相关性判断。存量 `PASS` 可用 `python -m bluepulse_backend.cli recheck-relevance` 预览并分批复判。见[修复、交接与验收记录](../docs/relevance-publication-recovery-2026-11-15.md)。

## 2026-11-09：只读健康检查与真实样本校准

`Pulse.bat --check-config` 只验证配置语法；`--check-health` 检查实际服务、worker 配置及内容链路；`--probe-model` 额外 GET 供应商 `/models`，不发送生成请求。检查不初始化或改写业务库、不启动或重启服务。退出 1 也可能是历史失败记录，应阅读具体降级项。普通启动完成后同样输出链路审计。

已生成私有的 120 条真实材料标注包，支持“导出已标注 HTML”后交回、离线恢复、多人导入和冲突裁决；人工尚未完成。现有门槛保持 60／65／76，不把旧 20 条或模型判断当作新金标。完整说明、组员步骤、隔离翻译与未来评测命令见[审查及校准交付](../docs/backend-audit-and-calibration-2026-11-09.md)。以下按日期保留的运行和试验记录是历史状态，以本节及各最新专项记录为准。

本目录从 2026-10-27 起逐步重建。当前本机业务库接入 15 个内置信源、常驻采集与研判 worker、真实公开阅读、自动精选、热点及日报刊期。功能、权限、来源覆盖和部署成熟度以本文最新运行记录和对应专项验收为准；早期按 M0–M2 阶段记录的描述仅反映当时状态，不代表当前实现。

2026-11-03 的[AIHOT 模型链路交接](../docs/aihot-model-pipeline-handoff-2026-11-03.md)记录的是当时的实施依据；其“事件、热点、日报和管理员后端仍未完成”状态已被后续代码与运行记录取代。当前实际能力、真实业务数据和仍待目标环境验收的事项以本文最新运行说明及[采集审计](../docs/source-collection-audit-2026-11-14.md)、[历史日报重建记录](../docs/daily-history-reconstruction-2026-11-15.md)为准。

**2026-11-05 本地真实稿进度：** 用户明确允许现有 15 源的摘录展示后，在备份原空库的前提下，默认 `data/bluepulse.db` 已装入 35 篇有原文链接的真实材料，35/35 完成真实模型分类，26 篇可由公开 API 阅读；15 源各至少有 1 篇公开详情。全文许可仍关闭，只展示摘要、分类和原站链接。该库来自 11-03 限量实采并追加 11-05 的受控采集，尚非持续生产部署。逐源结果、运行命令和备份位置见[真实分类与展示记录](../docs/real-public-flow-2026-11-05.md)。

**2026-11-06 更新：** 上句的全文许可状态是 11-05 的历史记录。用户随后明确打开当前 15 源的站内全文许可；默认本地库已备份并更新，详情 API 会返回采集正文。已新增保守 Fact 归组、未评分的近期精选快照、受保护的自动出稿排队与后台执行命令；定时任务及内部令牌未启用。实际结果、接口与限制见[自动出稿及归组记录](../docs/auto-publication-2026-11-06.md)。

**数据交接边界：** 上述 15 源、35 篇、26 篇公开、26 个 Fact 和 6 个精选席位都只存在于作者本机 SQLite 库；`backend/data/` 被 Git 忽略，拉取代码不会得到数据、模型回执或许可配置。接收方需要单独接收并校验快照，或自行限量重建；见[数据库交接说明](../docs/backend-data-handoff-2026-11-06.md)。

旧后端的人工选稿标注已从删除前备份恢复到忽略目录 `data/legacy-selection/`。20 条已确认金标准、40 条试标池和两份 95 条候选池的校验和与使用限制见[恢复记录](../docs/selection-recovery-2026-10-28.md)。这些数据未导入新数据库；旧标注脚本依赖旧模型，不能直接用于当前后端。

## 本地运行

在 `repo/backend` 下执行：

```powershell
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -e ".[test]"
.\.venv\Scripts\python.exe -m bluepulse_backend.cli initialize
```

数据库默认在 `backend/data/bluepulse.db`，可通过 `BLUEPULSE_DATABASE_URL` 指向独立数据库。`initialize` 在已有库需要升级时先做 SQLite 备份，再迁移并幂等注册七类和 15 个信源。新来源的摘录、全文、媒体与全文再分发许可默认关闭。切换运行实例前可执行 `python -m bluepulse_backend.cli backup` 对当前 SQLite 库生成独立备份，命令使用 SQLite 备份接口并校验副本完整性。

### 一键真实运行

双击 `Pulse.bat` 默认构建生产 Web，再启动 FastAPI、独立 worker 和 `next start`。脚本核验端口归属、API 就绪、目标库 worker 配置和同源代理，三项通过后打开浏览器。采集和模型处理默认启用，使用 `backend/.env` 的模型凭据。默认熔断沿用 AIHOT 的配置，每分钟 300 次、每小时 6,000 次、每滚动 24 小时 40,000 次，计入实际尝试和重试。已有环境设置优先。Windows PowerShell 可在同一窗口设置后执行 `..\Pulse.bat`。

一键脚本对默认库和 `BLUEPULSE_DATABASE_URL` 指定的库均运行 `initialize --local-live`。首次摘要策略为 15 个内置来源开启摘要和原文链接，并按 AIHOT 分级为未设置的门槛填入 T1＝60、T1.5＝65、T2＝76。全文策略单独按版本执行，为已确认的 15 源开启站内全文，已执行摘要策略的旧库也会补齐。数据库审计记录每个策略和变更。管理员明确设置和撤回继续生效，媒体与全文再分发仍由各自开关控制。已有公开稿件且精选为空时，启动后会打开「全部动态」。

外文公开稿提供中文标题、摘要和可公开的原文。来源允许站内全文时，已公开的外文稿进入后台中文全文翻译，包括未进入精选的稿件。Worker 会为已有公开稿补排任务，译文与当前正文修订绑定。文章公开后即可阅读，译文就绪前显示原文，就绪后详情默认显示中文，可切回原文。超过 6 万字符的译文标记为不完整。既有数据库升级前，可运行 `python -m bluepulse_backend.cli backup` 备份。

AI 导读采用 AIHOT 的答案前置规则，只写当前材料支持的新闻事实。独立推荐理由只在符合公开条件的精选代表稿展示。历史导读由维护命令显式更新，详见[文案与回填记录](../docs/ai-editorial-copy-2026-11-14.md)。

日报使用独立的单并发 worker 队列，启动即检查到期刊期，之后在北京时间整点和半点检查。日常新刊按首次收录时间编排，每天 08:00 截止；历史重建可显式按核实的原站发布时间归期，采用同一北京时间 08:00 边界。仅有发布日期的材料归入次日刊，不推造时分秒。两种编排均要求当前修订完成研判且可公开；待处理材料在状态说明中保留，完成后自动补入原刊并保存旧版本。停机漏采日常按来源时间与采集日志回查七天；显式历史区间不受首次收录、首次导入或七天限制。精选分数参与排序，全部合格事件可入正文或快讯。

历史刊期可通过 `python -m bluepulse_backend.cli daily-range --from-date 2026-11-01 --through-date 2026-11-15 --historical-source-dates` 只读预览。核对预览后，追加 `--execute --reason "历史刊期订正原因"` 按日期顺序逐期写入指定业务库；历史模式随刊期保存，worker 后续补刊沿用该模式。普通新刊继续使用首次收录模式。现有刊期只在内容变化时新增版本，旧版本保留。2026-11-15 的本机历史重建逐期结果和未完成覆盖说明见[真实日报补齐记录](../docs/daily-history-reconstruction-2026-11-15.md)。管理「运行」页分别显示出刊、更新、覆盖待补和失败日期。

一键启动的默认 SQLite 库使用 WAL，网页读取可以与采集和发布提交并行。备份请用 `cli backup`，以包含 WAL 中已提交的数据。

| 变量 | 用途 |
| --- | --- |
| `BLUEPULSE_COLLECT_ENABLED` | 一键启动默认 `1`，设为 `0` 可暂停真实采集 |
| `BLUEPULSE_MODEL_CALLS_ENABLED` | 一键启动默认 `1`，设为 `0` 可暂停真实模型请求 |
| `BLUEPULSE_TRANSLATION_ENABLED` | 常驻 Worker 默认 `1`，以 `0` 启动可暂停后台全文翻译。译文及队列保留，采集和其他研判继续。 |
| `BLUEPULSE_MODEL_BUDGET_MINUTE`、`_HOUR`、`_DAY` | 全名使用 `BLUEPULSE_MODEL_BUDGET_` 前缀。分别覆盖每分钟、小时和滚动 24 小时的正整数请求上限 |
| `BLUEPULSE_LOCAL_WEB_PORT`、`BLUEPULSE_LOCAL_API_PORT` | 一键脚本默认使用本机 `3000` 和 `8000`。脚本要求站点和 API 地址匹配这两个回环端口 |
| `BLUEPULSE_ADMIN_PASSWORD`、`BLUEPULSE_ADMIN_SESSION_SECRET` | 密码至少 12 字符，独立会话密钥至少 32 字符。配置后可进入 `/admin` |
| `BLUEPULSE_FEEDBACK_ENABLED` | 一键启动默认 `1`，同时启用 FastAPI 接收与 Next.js 反馈代理。设为 `0` 可关闭 |
| `BLUEPULSE_MEDIA_SECRET` | 配置独立签名密钥并批准来源媒体许可后启用签名图片 |
| `BLUEPULSE_MODEL_PRESETS`、`BLUEPULSE_MODELS` | 可选 JSON 对象。前者映射预设名到凭据文件绝对路径，后者映射能力到预设名。默认模型使用现有 `backend/.env` |

服务日志在 `backend/data/launcher/3000-8000/`。重复双击复用同一版本及配置的进程。更新版本或变更配置前，运行 `Pulse.bat --stop`，让 worker 排空在途任务后依次停止 Web 和 API。旧脚本启动的服务可在原窗口按 `Ctrl+C`，先等 worker 完成排空。使用 `Pulse.bat --dev` 启动开发 Web，或用 `Pulse.bat --check-config` 查看采集和模型配置。直接调用 Python worker 时仍需显式设置运行开关。

一键启动优先使用环境变量中的凭据。缺失的本机管理员密码、会话密钥和媒体密钥分别生成，用当前 Windows 用户的 DPAPI 加密保存。执行 `Pulse.bat --copy-admin-password` 将密码复制到剪贴板，在 `/admin` 粘贴登录。如果启动时在当前终端覆盖过管理员密码，使用同一环境执行复制命令。站点继续按目标库内的来源许可和精选门槛发布，公网部署另需配置实际 HTTPS 入口和反向代理。

管理员可在站内查看任务、恢复未知回执、调整来源许可和确认选稿门槛。模型预算统计已预留的真实请求尝试次数。

日常 worker 先读取完整的合格列表窗口，再通过独立队列补正文。首次导入每个信源最多 30 条，回看 12 个 30 天月。随后按首次导入时间前 48 小时收录新身份，已知条目可以订正。独立的采集、补正文、分析并发上限为 8、4、6。普通编辑信源根据近七天新增量在 15–60 分钟之间调节采集间隔。旧的限量诊断和隔离模型联调命令继续按各自的上限执行。

一键启动后的首次调度，以及 worker 检测到调度中断超过两分钟后，会立即检查全部启用的内置信源。已在排队的逐源任务继续跑。每次从第一页重扫，避免停机或断线期间新发布的条目改变分页位置；已提交的稿件和正文任务按文章身份、列表版本去重。连接或超时失败从 10 分钟开始退避，累计失败按指数延时至多 6 小时。正文临时失败且重试用完的条目，下次列表再次发现时可自动重排。

归档沿用 GOV.UK 和 HTX 的原分页，接入 NPCC、Biometric Update、PDS、江苏省公安厅和中国政府采购网的原站分页，以及新加坡 Police Life 站点使用的公开归档接口。Biometric Update 的归档按发布时间倒序排列，扫到整页早于收录窗口后记录已覆盖。其他入口遍历其当前 RSS 或已接入的站点地图。补到的材料经持久队列补正文、研判，符合规则的进入全部动态。页面保留原站日期。RSS 滚出且无已接入归档、源站下架或拒绝读取的条目会限制实际补采范围。

2026-11-14 采购入口核对发现，原自动任务只扫描中央公开招标列表，地方公开招标中的上海市公安局音视频系统和台州市公安局应用建设公告因此漏采。自动任务现沿用同一采购信源遍历中央和地方两个公开招标归档，兼容列表的短横线日期和正文的中文年月日。

### 一次性隔离联调

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.worker --live-test "$PWD\data\prelaunch-20261108"
```

该入口读取现有模型配置，先以 `/models` 预检，再在指定目录的独立 SQLite 库用选定的国内外信源运行。复用同一目录可以续跑，所有步骤和重试共享 30 次持久额度。统计写入 `report.json`，脱敏回执在隔离库。切换本地阅读服务时显式将 `BLUEPULSE_DATABASE_URL` 指到该库。信源许可与生产阈值按目标库管理。

## 模型 API 配置与限量检查（2026-11-06）

所有模型命令现在统一默认读取本目录的 `.env`（本工作区为 `D:/pulse/backend/.env`），显式 `--env` 优先；不再向项目外寻找或静默回退到旧配置文件。配置文件被 Git 忽略，密钥不放入前端或日志：

```dotenv
base_url=https://www.autodl.art/api/v1
key=在本机填写AutoDL模型API令牌
llm_id=DeepSeek-V4.1-Flash-1017
```

当前仅为 AutoDL 官方主机 `www.autodl.art` / `autodl.art` 上的 `DeepSeek-V4.1-Flash-1017` 增加专用参数：关闭思考、JSON 对象输出、非流式；分类上限 1024 token，评分上限 512 token，输入仍最多 4200 字符。DeepSeek 官方及其他提供方保持原有参数行为，不自动为其他 AutoDL 模型启用这一配置，也不自动降级参数、换模型或重试。切换模型后应重新验证兼容性。

在本目录运行以下命令，默认只显示未启用，不读取凭证、不联网、不建库：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.model_smoke_check
```

明确开启真实检查时，使用一个新的或为空的输出目录：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.model_smoke_check --execute --allow-paid-model --max-model-calls-total 3 --env "D:/pulse/backend/.env" --output-dir data/model-api-check/next-run-01
```

检查通过 `/models` 核验当前配置，再用明确标注的虚构警务测试材料执行一次分类和两次独立五轴评分；最多三次付费生成，任何一步失败立即停止。发送前持久化状态，收到响应后先保存脱敏回执再解析；不保存完整思考文本。输出目录中的 `report.json` 包含实际请求参数、回执、usage 和处理结果，`smoke.db` 为独立隔离库，来源摘录和全文许可均关闭，不写默认资讯库。非空目录拒绝重用，避免重复执行；未知结果不会自动重发，不应通过新建目录将其冒充续跑。该检查不是跨进程预算、完整生产回执系统或模型质量评测。

错误区分 `provider_output_truncated`（输出截断）、`provider_empty_content`（答案为空）、`provider_invalid_json`（JSON 无效）、`provider_invalid_schema`（字段不合约）和 `provider_http_*`（HTTP 错误）；超时和传输中断仍记为 `unknown`。分类和评分的失败回执保留安全诊断信息，包括 HTTP 状态、结束原因、request ID、耗时及 usage。当前 AutoDL 的实际模型和参数绑定分析版本；同一材料修订的旧 `started/unknown` 回执不会因参数版本变化而自动重发。

2026-11-06 已在本机完成一次真实三调用检查：中文标题／摘要／分类及两次评分全部通过，三个响应的思考 token 均为 0；正式数据库和密钥文件未变。测试材料未公开，来源精选门槛未校准，不将评分成功解释为可自动入选。调用用量、实测命令与边界见[模型 API 测试记录](../docs/model-api-smoke-2026-11-06.md)。

## 离线完整性检查

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.tmp/pytest
.\.venv\Scripts\python.exe -m bluepulse_backend.mock_check
.\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

`mock_check` 使用临时 SQLite 库和 `example.test`，输出逐源漏斗、处理结果与 HTTP 状态，退出后删除临时数据。它不会写正式库，也不会从网络采集。测试覆盖去重、修订、历史材料、来源失败、分析失败重试、结果未知、已存回执恢复、撤回、许可、精选门禁、分页与错误码。

## 限量真实试验

### 来源采集入口

GOV.UK publication 的英文 HTML 与 CSV 文字附件已接入限量提取；2026-11-04 的[复测记录](../docs/govuk-text-attachment-2026-11-04.md)记录了附件原链接、表格结构、资产主机 robots 与两种格式逐行一致的结果。同一表格不重复并入正文；PDF 与多媒体未处理。11-04 试验时来源公开许可仍关闭，11-05 的本地摘录许可变更另见最新记录。

2026-10-29 的前五站只读探针见工作区根目录[《前五信源采集探针》](../../前五信源采集探针-2026-10-29.md)。探针每站最多检查 3 个详情，只输出元数据与正文长度，不写业务库或调用模型：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.top5_probe --source npcc --max-items 3 --execute --output data/probe-npcc-next.json
```

试验来源目录包括 GOV.UK、NIST Public Safety、NIST Forensic Science、中国政府采购网、NPCC News、江苏省公安厅警务动态、Police Digital Service、Biometric Update 执法栏目、HTX News、Police Science & Technology、StateScoop 执法技术栏目、NIST Information Technology、NIST Standards、Europol Newsroom 和 Singapore Police Force Police Life。NIJ 技术专题已按用户决定退出当前活跃目录，历史试验数据仍保留。选源依据、每源状态与采集门禁见[信源与采集链路记录](../docs/source-collection-2026-10-28.md)、[新增信源试验](../../新增信源试验-2026-10-29.md)、[第 6–9 项扩源试验](../../信源6到9试验-2026-10-29.md)、[新增五信源探针](../../新增五信源探针-2026-10-30.md)、[三站提取路径复查](../../三个信源提取路径复查-2026-10-30.md)、[Police Science 自动采集复测](<../../Police Science自动采集复测-2026-10-31.md>)、[新增三信源试验](../../新增三信源试验-2026-10-31.md)及[新增两信源试验](../../新增两信源试验-2026-10-31.md)。默认 `preview` 只读外站、最多返回 2 条且不写数据库或调用模型：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.source_collection --source ccgp-policing-tech --mode preview --max-items 2 --execute
```

`--mode ingest` 需提供已迁移的 `--database-url`，材料保持待分析状态；`--mode ingest-analyze` 还需 `--allow-paid-model`，默认从 `backend/.env` 读取模型配置（可用 `--env` 显式指定），调用前核验 `/models`，通过 `--max-model-calls` 限制本次分析次数（1–5）。新建来源默认不允许对外摘录或全文展示；核对来源条款和内容质量后才可调整公开许可。入口不自动定时运行，也不导入旧标注。

### 自动触发与诊断（2026-11-04）

新的 `source_worker` 是可由 Windows 任务计划程序调用的命令入口，也能在一次进程中按间隔运行限定次数。每次对现有 15 入口最多取 2 条；网络超时、传输错误和 HTTP 5xx 最多重试 2 次，每次都是独立 `SourceRun`，不会重试 robots 禁止、403、429 或解析错误。结构化 JSON 诊断保存在 `data/source-worker/`。先对**单独已迁移库**运行，例如：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.source_worker --execute --database-url sqlite:///D:/path/to/isolated.db --max-items 2 --retry-attempts 2 --report-dir data/source-worker
```

显式追加 `--allow-paid-model --max-model-calls-total 4` 才会核验模型并处理已采材料；该上限覆盖本进程全部来源和周期。当前相关稿通常占 **1 次分类＋2 次独立五轴评分**，所以 4 次上限通常只能完整处理 1 篇相关稿；额度不足时保存第一分并在下轮续做第二分。当前只需分类和公开时追加 `--classification-only`，不会进行五轴评分。可加 `--cycles 2 --interval-seconds 3600` 自动重复两轮；进程退出后预算不跨进程累计。模型断线结果未知时保留回执待处置，不自动重发。每份正文至少 **300 个非空白字符**才进入自动模型处理及公开资格；不强制打开附件，旧稿仍可进入 `period=all`。模型分类判相关、给出摘要和至少一类后，若来源已允许摘录，自动进入公开列表，无人工审核步骤。五轴双评分只决定精选候选及展示的 `importance_score`；各来源门槛默认未校准，完成两分也不会自动入选首页。每轮按当前来源权限重新投影已分析材料，许可打开或关闭都不重复付费。新来源代码默认许可仍关闭，模型结果不会自行更改许可；11-05 本地库已按用户授权显式打开 15 源摘录许可。详情全文仍由 `full_text_allowed` 独立控制。实测与边界见[自动采集及收紧记录](../docs/source-automation-2026-11-04.md)、[五轴双评分记录](../docs/dual-selection-scoring-2026-11-04.md)。

### 首批内部选稿试运行

首批 4 篇官方原文的[试运行结果](../docs/editorial-pilot-result-2026-11-03.md)从已有本地 `baseline-*.json` 和主题复核记录生成，不发网络请求、不调用模型，也不写默认业务库。在 `repo/backend` 下，使用一个**尚不存在或为空**的输出目录：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.editorial_pilot prepare --selection-file config/editorial-pilot-4.json --input-dir data/source-validation --output-dir data/editorial-pilot/first-batch
.\.venv\Scripts\python.exe -m bluepulse_backend.editorial_pilot record --output-dir data/editorial-pilot/first-batch --review-file data/editorial-pilot/first-batch/review-first-pass.json
```

`prepare` 在独立 `editorial-pilot.db` 导入并重放同批候选，生成含正文与证据段落的本地 `packet.json` 和可编辑的 `review-template.json`。若需重新准备，请指定新的空目录。复核者填写 `decision=pending/advance/hold/reject`、姓名、理由、原页与逐项事实检查；`advance` 只有原页和证据锚点都核对后才可记录。`record` 将决定绑定材料修订与内容哈希，发现修订或来源许可变化即拒绝记录，写出带时间戳的内部结果文件。这里的 `advance` 仅指进入下一步人工编辑，**不修改材料公开状态、来源许可或正式库**；最终采用和公开仍须单独审批与政策核对。

### 15 源单日全流程试跑

2026-11-04 的[真实稿本地闭环试验](../docs/real-article-local-closure-2026-11-04.md)从 GOV.UK 限量采集 2 条、对其中 1 条做 1 次真实模型分类，在隐藏隔离库验证 0 公开；再复制为仅供本机测试的展示库，实际核对分类列表和详情页。运行命令、逐项结果及模型导读的事实措辞问题见报告。常规 `source_collection` 的 GOV.UK/NIST 路径已统一进行 robots 预检，失败不会继续访问搜索或 RSS。

[2026-11-03 实时端到端限量测试](../docs/live-end-to-end-2026-11-03.md)在新隔离库直接联网采集现有 15 个入口、每源最多 2 条；首轮 Europol robots 请求传输故障在同规则复测后成功，最终 30 条入库，4 条代表样本完成真实模型分类，真实稿公开数为 0。命令保留逐源请求、正文、日期、重放去重及 API 证据。新空目录运行（付费模型调用需显式开启，最多 4 次）：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.live_end_to_end --execute --allow-paid-model --max-items 2 --max-model-calls 4 --output-dir data/live-end-to-end/next-run
```

仅采集与入库时省略 `--allow-paid-model` 并设 `--max-model-calls 0`；失败单源可在同一目录加 `--retry-source europol-news` 复测。不要把这次限量成功解释为跨日期稳定或全部 30 条完成分类。

[2026-11-03 试跑报告](../docs/full-day-pilot-2026-11-03.md)用 11-01 留存的 15 × 2 篇归档样本，在独立库完成导入、去重、分析回执、主题关系和 API 检查。它使用人工复核标签作为固定分析输入，30 篇均被处理；6 篇进入内部待审，15 篇暂缓，9 篇拒绝。真实稿因来源公开许可门禁而不会显示；分类列表和详情的正向接口契约由**另一独立库的合成许可样本**验证。正式业务库未写入、文章未公开。前端当前七类已对应新库 taxonomy；正式库须在部署准备完成后单独同步。

在 `repo/backend` 下指定新的空输出目录复跑：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.full_day_pilot --output-dir data/full-day-pilot/replay-01
```

另对 4 篇代表样本做过真实模型分类试验，最大调用数与实际调用数都是 4；3 篇与人工口径一致，GOV.UK 附件证据不足的样本被模型判为主题相关，仍须由证据门禁暂缓。脱敏回执与限制见同一报告。确需重跑模型核验时，显式使用新的隔离输出目录和调用上限：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.full_day_model_probe --execute --allow-paid-model --max-model-calls 4 --output-dir data/full-day-pilot/model-replay-01
```

### 文章去重与新旧稿

[去重与日期验证报告](../docs/dedup-freshness-2026-11-03.md)记录了归档 60 条入口样本的隔离回放：同 URL 后为 59 条材料，另识别 NPCC/PDS 一组不同 URL 的高置信同稿，独立正文为 58 份；StateScoop 4 条均判历史稿。入库只自动关联同标题、同发布日期、正文高度重合的同稿；镜像保留来源证据但不重复调用模型或进入公开列表。仅有日期的页面不会被当作精确到小时的发布，`24h` 列表排除这类材料。使用新空目录复跑：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.dedup_freshness_pilot --output-dir data/dedup-freshness-pilot/replay-next
```

### 15 源逐日限量验证

采集方式、历史故障及 2026-11-01 首轮结果见 [15 源台账](../docs/source-validation-ledger-2026-11-01.md)、[稳定性与正文质量记录](../docs/source-validation-baseline-2026-11-01.md)和[主题质量抽查](../docs/source-quality-2026-11-02.md)。在 `repo/backend` 下每日执行一次；网络命令每入口最多 2 篇，不调用模型，原响应只在本地忽略目录保存每源首篇，`observation.db` 是独立观察库：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.source_validation --max-items 2 --execute
.\.venv\Scripts\python.exe -m bluepulse_backend.source_validation_summary --output data/source-validation/daily-summary.csv
.\.venv\Scripts\python.exe -m bluepulse_backend.source_validation_compare
```

如需复测单源，在第一条命令加 `--source npcc` 等 slug。每次留下不同时间戳的 `baseline-*.json` 和 `review-*.json`；review 模板的 `topic_fit`（`direct/adjacent/off`）、正文清洁度、证据充分度和选稿适配度由人工填写，不能用 `full_text` 自动代替。单次专题质量抽样可显式运行 `--source npcc --max-items 5 --quality-sample --execute`；日常命令的默认上限仍为 2。标注后按采集日期输出样本主题密度：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.source_quality_summary --as-of 2026-11-02 --run-from 2026-11-01 --run-to 2026-11-02 --new-only --output-csv data/source-validation/source-quality-2026-11-02.csv --output-json data/source-validation/source-quality-2026-11-02.json
```

`--new-only` 按本地归档的首次发现日排除更早已采 URL；逐日或滚动质量密度请保留此前基线文件。

此密度分母为已标注的来源 × 不同 URL，不能当成全站或未来供稿密度；JSON 另列跨入口同 URL/同标题重叠。汇总 CSV 按自然日及来源记录所有运行；同日重试不覆盖首跑，`same_snapshot_duplicate` 为本次同一候选重放的机制检查。`database_modes=longitudinal` 时的 `duplicate` 才反映观察库既有 URL；11-01 早期文件标为 `isolated`，其多次 `new` 来自不同临时库，跨日基数以 `observation-seed.json` 的 30 条为准。每天检查失败阶段和原始发布日期，约 14 天后再按独立日期评审；无新稿与访问失败分开统计。`observation.db` 与旧的单轮 `baseline-*.db` 均在 `backend/data/`，不会写默认 `bluepulse.db`。本轮未调用模型；后续若做模型质量抽样须单独指定少量样本和明确调用上限。

`backend/.env` 使用 `base_url`、`key`、`llm_id` 三个字段；也可用 `--env` 显式指定。密钥不得写入命令、日志、Git 或前端环境变量。试验命令：

```powershell
.\.venv\Scripts\python.exe -m bluepulse_backend.live_pilot --execute
```

命令只读 [GOV.UK Search/Content API](https://docs.publishing.service.gov.uk/repos/search-api/using-the-search-api.html) 和 [NIST Public Safety RSS](https://www.nist.gov/coo/nist-rss-feeds)；NIST 从 RSS 发现后，再限量读取官方详情正文。每源最多两条，模型总调用最多两次。请求限制 HTTPS 主机、响应大小、超时、重定向和输入/输出 token 数。每次生成独立的 `backend/data/live-pilot-*.db`；两个试验来源均设置 `excerpt_allowed=false`，不会进入正式公开 API。脱敏结果写入工作区根目录的 `真实采集试验.md`。

模型调用前通过只读 `/models` 核验配置 ID。若未列出，采集仍运行但模型调用上限自动降为零。`started/unknown` 的付费尝试不会自动重发。继续试验应在核对服务端模型和旧回执后，使用 `live_pilot_resume` 只处理此前未调用的材料。

## 已有匿名接口

| 路径 | 当前状态 |
| --- | --- |
| `GET /api/v1/health/live`、`health/ready` | 存活/迁移就绪 |
| `GET /api/v1/sources`、`taxonomy` | 来源与七主题目录 |
| `GET /api/v1/articles`、`articles/{uuid}`、`articles/availability` | 公开文章筛选、详情、收藏可用性；保留 UUID、游标、snake_case |
| `GET /api/v1/home/recently-collected` | 最近收录的公开文章，最多六条 |
| `GET /api/v1/home/featured` | 读取显式精选快照；未生成时 `generated_at=null, items=[]` |
| `GET /api/v1/site/timeline`、`site/groups/{fact_id}/reports` | 近 30 日已入选材料的保守 Fact 归组时间线及同事实公开报道；热点仍为空 |
| `GET /api/v1/agent`、`agent/latest`、`agent/search` | Markdown 接入说明与只读 JSON 最新/关键词查询；需配置 `BLUEPULSE_SITE_ORIGIN`，不返回正文或模型内部信息 |
| `POST /api/v1/internal/auto-publication/jobs`、`GET /api/v1/internal/auto-publication/jobs/{uuid}` | 内部令牌保护的自动出稿任务排队与状态读取；未配置令牌时为 503，HTTP 请求不执行采集或模型 |
| `GET /api/v1/entities` | 已取得原文名称证据且符合当前公开政策的实体目录 |

统一错误为 `{error:{code,message,request_id}}`，响应包含 `X-Request-ID`。`/openapi.json` 提供路径、参数和响应模型。`articles` 支持 `period/topic/region/source/source_type/entity/tag/q/sort/cursor/limit`。搜索可以匹配当前许可公开的正文和译文，Agent 搜索限标题及公开摘要。不公开的详情统一返回 404，历史材料仍可在 `period=all` 中阅读。阅读默认提供摘要和原站链接，来源许可决定全文和媒体。

Agent JSON 与文章列表复用当前公开资格查询；先过滤再分页。`agent/latest` 默认原发布日近 7 天、10 条，另可选 `24h/30d`；24 小时只含精确发布时间。`agent/search` 默认全库、10 条，只查公开标题与摘要，`q` 去空格后为 2–200 字符；两接口 `limit` 为 1–30。返回 `schema_version/query/items`，每篇含日期精度、首次收录时间、固定站点地址生成的站内链接及原文链接。未配置 `BLUEPULSE_SITE_ORIGIN` 时返回 503；本机可显式设置如 `http://127.0.0.1:3000`，部署时使用实际公开站点地址。MCP 不在本轮范围，字段与验收见[Agent 后端指南](../docs/agent-access-backend-guide.md)。

## 当前运行边界

- 上述限量试验章节为历史记录。日常采集与模型处理使用持久 worker，内部任务 CLI 也走同一队列。历史探针及烟测用于隔离诊断。
- 当前 15 个入口仍有间歇连接、robots、日期精度和当期供稿限制。正式运行按目标库内的来源许可与校准门槛发布。未校准的两次评分可以留档和人工查看。
- 本轮验证面向 SQLite 和本机部署。持续运行可用率、警务金标校准与实验室公网部署属于上线前的独立验收条件。详见 [闭环验收记录](../docs/backend-prelaunch-2026-11-08.md)。
