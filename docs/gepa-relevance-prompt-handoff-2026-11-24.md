# 警务科技新闻相关性提示词 GEPA 优化交接

核对日期为 2026-11-24。工作区为 `D:/311实验室实用项目/bluepulse`，当前分支 `main`，提交 `105e135`。本文根据当前源码和本机文件整理，供新 agent 从数据核对、基线评测开始工作。

## 1. 用户希望优化什么

优化模型 API 判断一篇材料是否符合「警务科技新闻」标准的提示词。核心对象是 `editorial.py` 的 `PREFILTER`，以及其实际执行结果。人工标准见 `docs/selection-annotation-guide.md` 第 1 节。

相关性合格意味着可以继续进入「全部动态」发布检查。相关稿即使价值分低，也可以公开。首页精选还需要两次独立五轴评分、来源门槛、归组和信息增量等条件。本次 GEPA 的主指标应依据 `gold.relevance`。人工 `gold.select` 记录的是精选判断。

交付应包含可复现的开发集优化、基线与候选提示词对照、逐条错例、调用用量，以及通过验证的提示词候选。当前会话仅准备交接，尚未安装 GEPA、执行优化或产生新版提示词。

## 2. 新 agent 先读哪些文件

以下路径均相对仓库根目录。

| 顺序  | 文件                                                                                                                                                       | 阅读目的                                                                       |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| 1   | `AGENTS.md`、`README.md`、`backend/README.md`                                                                                                              | 协作约定、当前系统范围、运行和模型配置                                                        |
| 2   | `docs/selection-annotation-guide.md`                                                                                                                     | 人工相关性标准、潜在线索、边界与标签定义。优先看顶部更新及第 1 节                                         |
| 3   | `backend/bluepulse_backend/editorial.py`                                                                                                                 | `PREFILTER`、`PREFILTER_VERSION`、`run_prefilter`、`analyze`、`apply_analysis` |
| 4   | `backend/bluepulse_backend/editorial_copy.py`                                                                                                            | 共享 `SAFETY`，它被拼入预筛系统提示词                                                    |
| 5   | `backend/bluepulse_backend/selection_packet.py`                                                                                                          | HTML 标注解析、材料绑定、多人冲突、冻结包与划分校验                                               |
| 6   | `backend/bluepulse_backend/selection_evaluation.py`                                                                                                      | 现有独立评测、相关性指标、隔离回执与恢复规则                                                     |
| 7   | `backend/bluepulse_backend/model_steps.py`、`live_model.py`、`receipts.py`                                                                                 | 真实 API 调用、模型别名、响应解析、请求身份和付费回执                                              |
| 8   | `backend/bluepulse_backend/publication.py`、`worker.py`                                                                                                   | 筛选结果如何参与公开门槛，以及实际 Worker 入口                                                |
| 9   | `docs/relevance-publication-recovery-2026-11-15.md`                                                                                                      | 历史发布回归、真实模型基线和已知错例                                                         |
| 10  | `backend/tests/test_editorial_steps.py`、`test_selection_packet.py`、`test_selection_evaluation.py`、`test_auto_publication.py`、`test_relevance_recheck.py` | 模型输出校验、数据合并、评测和发布行为约束                                                      |

`docs/aihot-understanding.md`、`docs/aihot-backend-stage-map.md` 记录上游机制与源码索引。项目约定实施 AIHOT 派生行为前应阅读这两份文件。历史索引中的 `D:/AIHOT` 在本机本次核对时不存在。

## 3. 人工标准与输出契约

| 人工标签         | 当前模型结果    | 标准摘要                                  |
| ------------ | --------- | ------------------------------------- |
| `direct`     | `PASS`    | 具体警务技术应用、建设、研究、评估或直接治理这些技术的政策是报道重点    |
| `potential`  | `PASS`    | 日常警务稿有值得追踪的技术应用或方法改进线索，或上游技术变化有明确警务用途 |
| `irrelevant` | `BLOCK`   | 普通案件、会议、人事、宣传、常规装备等，缺少上述技术用途和具体线索     |
| `uncertain`  | `UNKNOWN` | 已提供材料不足以支持明确结论，保留为人工不确定标签             |

模型输出 JSON 对象 `{label, relevance, reason, evidence}`。生产校验的关键行为如下。

- `PASS` 需要 `relevance` 为 `direct` 或 `potential`，有非空理由，并给出标题或正文中长度 4–500 的连续引文。
- 服务端归一化空白后核对引文是否出现在同一个标题或正文字符串中。无法核实引文、缺少理由或相关类型不合法的 `PASS` 会降为 `UNKNOWN`。
- `BLOCK` 若输入缺完整正文或正文为空，会降为 `UNKNOWN`。非法标签、错误字段类型进入现有异常处理。
- 当前程序验证引文出处。引文是否足以证明具体警务用途，由模型结合人工标准判断。仅引用原文中的通用设备名词仍可能通过格式与出处检查，需通过真实错例评测语义准确性。
- `UNKNOWN` 与 `BLOCK` 都停止自动分析后续步骤。公开读取还有来源许可、分类、中文摘要、正文证据、撤回和去重检查，人工相关性覆盖另有审计。

生产 `analyze` 输入是 `{title, text, bodyStatus}`。正文优先使用 `source_body`，缺失时用 `source_summary`，截取前 12,000 字符。预筛输出预算为 600 tokens，`LiveAnalyzer` 默认 temperature 为 0，并有供应商兼容选项。GEPA 应通过相同的输入预处理和 `run_prefilter` 取得最终判定，同时记录原始响应与服务端降级结果。

`PREFILTER_VERSION` 是完整 `PREFILTER` 的哈希。优化时还需记录共享 `SAFETY`、模型及调用配置，保证候选与基线可追溯。

## 4. 当前本机真正可用的数据

用户最近提供了根目录 `标注内容/` 下的四份回传 HTML，均属于 `pulse-review-454c2acef1bc39b1`。

| 文件                                                       | 已确认记录数 | 覆盖材料数 |
| -------------------------------------------------------- | ------:| -----:|
| `pulse-review-pulse-review-454c2acef1bc39b1-成果-已标注.html` | 7      | 6     |
| `pulse-review-pulse-review-454c2acef1bc39b1-林思展-已标.html` | 26     | 21    |
| `pulse-review-pulse-review-454c2acef1bc39b1-王琳钰-已标.html` | 14     | 13    |
| `pulse-review-pulse-review-454c2acef1bc39b1-钱晨璐-已标.html` | 35     | 35    |

四份文件的内嵌 `script#packet` 一致，包含同一批 120 篇冻结材料、原文和 ID／修订／内容哈希。内嵌 `script#embedded-review` 通过现有 `read_reviews` 安全解析，读取时无需执行 HTML 中的脚本。

按 record_id 去重合并后有 82 条已确认记录，覆盖 48 篇。使用源码现有 `consensus` 校验得到 27 篇 `confirmed`、21 篇 `conflict`、72 篇 `pending`。这些是全包统计，尚未按训练或留出划分。冲突判定包含人工理由的分歧，21 篇冲突不全代表相关性标签相反。同一人同篇多次确认时以最新时间为准，同时间分歧保留。

新 agent 应先整理合并结果及冲突清单。原始回传文件和全部人工理由应保留。冲突样本在人工裁定前保留未决状态，待标草稿也应保持其状态。

历史文档曾使用 20 篇确认样本，开发 15、留出 5。以下历史路径本次均未找到。

- `backend/data/selection-review-20261109/`，包括其 `manifest.private.json`。
- `backend/data/policepulse-launch-20261113/annotated-review.html`。
- `backend/data/relevance-eval-37f092a6-dev-connected/`。
- `backend/data/relevance-eval-37f092a6-holdout-connected/`。

原标注包的私有划分和来源门槛也没有在本机找到。回传 HTML 没有这些完整私有字段。现有 `load_packet` 会检查 120 条材料、固定划分、输入指纹和来源设置，直接把 HTML 放到 `--packet-dir` 不能运行。应优先找回原清单。若建立新的 GEPA 数据版本，要记录划分依据和同事件去重，另立版本，保留旧实验的身份。

本机 `标注内容/` 当前为未跟踪目录。新会话在同一工作区可以读取，其他机器需另行取得这四份文件。

## 5. GEPA 接入与评测方案

本仓库未包含 GEPA 实现，`backend/pyproject.toml` 未声明 GEPA 或 DSPy，本机后端虚拟环境也未安装 `gepa`、`dspy`。新 agent 应根据届时官方仓库和文档核对版本、适配器接口，再选择独立 GEPA 或 DSPy 集成。优化开始前记录所用版本及反思模型、任务模型的各自配置。

建议先复用现有 `Steps` 和 `run_prefilter` 封装相关性评估入口。现有 `selection_evaluation.evaluate_case` 对每个 PASS 继续做两次五轴评分，因此每条最多三次请求，且报告总体分数针对精选候选。专门优化预筛时，一次任务模型判定即可产生相关性结果，GEPA 的反思请求和候选复测另行计数。

当前 `PREFILTER` 是模块常量，尚无候选提示词参数。候选注入入口需明确绑定完整提示词及其哈希，确保每个候选调用真实校验函数。付费回执身份已包括提示词和输入哈希，优化适配还需隔离实验输出，防止不同候选共用旧预测或混入原实验进度。

执行顺序建议如下。

1. 冻结现有提示词与输入规则，核对人工回传、冲突和可用材料，建立带指纹的数据版本。
2. 划分开发、候选验证与最终留出。依据同一事件或近重复报道分组，防止同事件进入训练和留出。恢复历史划分时记录已知评测历史。
3. 先跑真实 API 基线，逐条保存模型原始输出、服务端最终输出、人工标签及失败原因，确认现有模型配置可用。
4. 在开发集运行 GEPA。反馈包括错例的人工判据、原文支撑、引文错误和降为 UNKNOWN 的原因。任务模型输入只包含新闻材料，人工答案用于评估和反思。
5. 在候选验证集比较最终 PASS 的 precision、recall、F1，以及 UNKNOWN、格式错误、引文失败和调用失败。开发集可选候选，最终留出用于定稿后的验证。
6. 将最终候选接回真实分析入口作小批量冒烟，分别核对相关性通过与后续公开结果。发布结果需解释来源许可等额外条件。

可先采用「验证后 PASS 的相关性 F1」作为候选目标，同时独立报告误推与漏判。具体权重、可接受误推率和停止条件尚未确定，需结合基线与人工用途定下并写入实验配置。人工 `uncertain` 单独报告。所有确定相关的 `direct/potential` 都计入召回分母，包括被 UNKNOWN 暂缓的相关稿，避免只统计成功判定后虚高。

需单列中文／外文、direct／potential、上游技术、采购、日常警务中的技术线索、技术治理和缺正文样本的结果。小样本零分母指标保留 null。

## 6. 历史回归与边界用例

`2eb77b3` 引入的 `label != "BLOCK"` 曾让 UNKNOWN 进入自动公开流程，当前代码已恢复 PASS 门禁。优化候选应保持正向举证和现有服务端校验契约。

历史真实模型评测在 20 条上得到 3 条人工无关稿均被挡住、16 条人工相关稿通过 13 条。此数字属于旧实验。新多人标注需建立独立基线。

- 警服与普通装备采购、只改采购时间的公告、普通案件通报、科技机构公益活动，应能识别其实际内容。
- 昆山公安打假模型案例曾因模型拼接两段引文而被降为 UNKNOWN。需区分相关性判断正确与引用生成失败。
- 只有获奖项目名称的报道，以及基金申请通知，曾出现标签与理由边界争议，需人工复核。
- 联合打击手机盗窃的普通 IMEI 建议，曾被判 PASS 并进入精选候选。相关性与精选误选分别统计。
- 有具体警务用途的视频网络运维、低空救援、数智预警、警务人脸识别评估，以及有明确警务用途的上游技术，是需保留的正例方向。

以上方向可用于补充人工确认的开发样本。历史留出错例已在旧文档公开讨论过，新最终留出应记录这一信息暴露情况。

## 7. 配置、验证与交付

凭据由现有 `backend/.env` 入口读取，具体以 `load_local_credentials` 为准。`BLUEPULSE_MODEL_PRESETS` 映射配置文件，`BLUEPULSE_MODELS` 和数据库 `admin_model_settings` 共同决定能力别名。原评测器只读业务库里的 prefilter／score 模型设置，回执写到输出目录的 `receipts.sqlite3`。本次没有读取或外发密钥，也没有验证当前 API 可用性。

GEPA 会增加反思与多轮复测费用。应记录任务调用、反思调用、实际尝试、token、耗时和缓存复用，并配置本次实验的总预算。既有付费请求先存回执，结果未知时按 `ReceiptUnknown` 处理。全文翻译曾按用户要求暂停，接入优化实验时沿用该运行约束。

现有评测 CLI 可用 `--help` 查看。其正式运行依赖有效 packet、私有 manifest、确认标注和业务库模型设置，当前需要先补齐这些输入。

```powershell
Set-Location -LiteralPath 'D:\311实验室实用项目\bluepulse'
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests/test_editorial_steps.py backend/tests/test_selection_packet.py backend/tests/test_selection_evaluation.py backend/tests/test_auto_publication.py backend/tests/test_relevance_recheck.py
Push-Location backend
.\.venv\Scripts\python.exe -m bluepulse_backend.selection_evaluation --help
Pop-Location
```

完成后交付候选提示词、GEPA 适配与依赖版本、冻结划分与样本指纹、基线和候选报告、逐条错例、费用统计，以及恢复或复验说明。实验目录可放 `backend/data/gepa-relevance-日期-版本/`。写回仓库的文档和代码与本机原文、标注、密钥分别按现有管理方式处理。

## 8. 可直接给新 agent 的开场任务

> 阅读本交接及对应源码，用 GEPA 优化 Pulse 的警务科技新闻相关性预筛提示词。先核对四份回传 HTML、数据冲突和缺失的私有划分文件，确认可用金标与数据版本。沿用生产输入、PASS/BLOCK/UNKNOWN 契约、连续引文校验和付费回执机制，建立真实模型基线后再优化。以人工相关性标签评估误推、漏判和未决，保留低价值但相关稿的通过能力。最终给出可复现的候选提示词、评测与错例，并通过现有入口验证其实际判定。
