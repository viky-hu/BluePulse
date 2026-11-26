# Pulse 阅读界面轻量优化验收（2026-11-23）

## 范围与源码对应

本轮在 `main` 基于 `105e135` 实施，仅修改精选／全部动态共享展示和对应文档。开工时已有未跟踪文件 `docs/backend-feedback-source-balance-and-editorial-quality-2026-11-17.md`，未修改或纳入交付。

| 原始源码 | 保留的复用内容 | Pulse 本轮适配 |
| --- | --- | --- |
| `D:/AIHOT/apps/web/app/features/feed/FeedItem.tsx`、`parts.tsx` | 来源、时间、评分、收藏、阅读记录、媒体及归组条件 | 紧凑评分显示“AI＋分数”；普通资讯卡片取消默认／悬浮阴影，保留边框及轻微悬浮位移；手机普通摘要最多三行 |
| AIHOT `features/feed/Filters.tsx`、`components/ui/Tabs.tsx` 对应的现有 Pulse FeedToolbar／PillTabs | 分类顺序、链接、搜索、滑块和选中项自动滚入可见区 | 只将并排工具栏的内容容器断点由 760px 提高到 960px，不足时搜索另起一行 |
| `D:/AIHOT/apps/web/app/components/ui/Page.tsx` 的 EmptyState | 标题、说明、可选操作及现有状态区分 | 精选与全部动态请求失败使用统一说明；新增共享 RequestErrorDetails，以原生 details 展示原错误字符串 |

AIHOT 原 MIT 与 `Copyright (c) 2026 数字生命卡兹克` 声明保留。Pulse Logo、字体、菜单、绿色垫板、p0 白纸、导航和 PillTabs 动画参数均未调整。

## 实现说明

- 错误说明为“暂时无法获取资讯，请稍后重试。”；错误详情默认收起，空白错误不显示入口。错误字符串作为 React 文本原样渲染，长编号可换行，不修改共享请求函数。
- details 位于说明段落之外。summary 与状态操作至少 44px 高，并提供键盘焦点样式；原有重试、返回第一页条件保持原样。
- 紧凑评分保留数值、颜色分档、取整、无效值隐藏和完整无障碍说明。手机收藏按钮仍为 44×44px。
- 手机普通摘要保持 14.5px 字号、1.7 行高，最多三行；标题仍最多两行。X 帖子、引用文本、推荐理由及单篇正文不变。
- 没有新增依赖、公共 API 或公共数据类型，没有数据库迁移、后端改动及新增后端接口依赖；缓存和本地状态逻辑不变。源码未发送给 Taste。

## 检查结果

`pnpm lint`、`pnpm build` 均退出 0，生产构建的编译、TypeScript 与页面生成完成。初次沙箱内执行被 Corepack 下载所需网络阻断，随后在批准的沙箱外执行成功。只读代码审查未发现需要修复项；`git diff --check` 通过。

| 检查 | 结果与证据 |
| --- | --- |
| 1280×720 全部动态 | 分类完整显示至“其它”，搜索独占第二行；分类滚动容器 clientWidth／scrollWidth 均为 829px，分类本体宽 686px |
| 1440×805 全部动态与精选 | 按内容容器断点分行，菜单、白纸及时间轴保持原构图；截图见下 |
| 390×844 手机 | 显示“AI 94”等标识，长英文来源与收藏区域并列；收藏按钮实测 44×44px；普通摘要显示三行，字号 14.5px、行高 24.65px |
| 全部动态真实错误 | API 返回 503，主文案不展示编号；Enter 展开、Space 收起技术详情，完整 HTTP 状态和请求编号仍可读 |
| 精选真实错误 | timeline API 返回 503，主文案与全部动态一致，技术详情保留“精选暂时无法载入（503）。”；键盘展开／收起正常 |
| 手机详情及抽屉 | 技术详情可点击展开，summary 实测高 44px；筛选抽屉可打开并关闭。本轮使用手机视口，未模拟实体触摸设备 |
| 重试 | 全部动态点击重试后重新请求，后端仍返回 503；不替换为演示数据 |
| 筛选 | 国内、国外、“其它”分别更新为 region=domestic、region=foreign、topic=other；保留 mock=1 |
| 搜索与空态 | 中文“核验”提交后 q 与当前分类共存；清空再提交移除 q；不存在的检索词呈现“没有找到相关内容”，与请求失败区分 |
| 分页 | 下一页使用 cursor=mock-all-40；上一页回到 /all?mock=1 |
| 收藏与阅读返回 | 收藏／取消收藏的 aria-pressed 分别为 true／false；进入文章并返回后，主滚动位置均为 342.6667px，阅读状态显示保留 |
| reduced-motion | 静态核对：既有 reduce 媒体规则仍关闭动画与过渡，card:hover 位移仍为 none；新增 details 无动画。本轮浏览器控制仅提供视口和可见性能力，未完成实际 reduce 环境交互验收，不列为浏览器通过项 |

有内容的检查均显式使用 `mock=1`，仅验证前端排版与交互，不视为真实新闻、生产业务或后端完成。正常请求的 articles、taxonomy、timeline 本次均返回 503；本轮未启动 API、采集或模型调用。未接入、分类不可用、空白错误与无效评分分支经过静态核对，未逐项通过服务端故障注入验证。真实空库、有真实内容、实体触摸及实际 reduced-motion 环境仍需在具备对应条件时复核。

## 前后截图

修改前截图由当前 HEAD `105e135` 的源码临时副本生成，存放在忽略的 `.next` 目录中运行对照预览，未覆盖工作区、未创建分支或 worktree。两份演示数据的时间会随生成时刻变化；截图中的 Next.js 开发工具标记不属于产品 UI。预览进程均已停止。

### 桌面 1280×720

修改前：

![修改前桌面](screenshots/reading-polish-2026-11-23/before-1280.jpg)

修改后：

![修改后桌面](screenshots/reading-polish-2026-11-23/all-1280.jpg)

### 手机 390×844

修改前：

![修改前手机](screenshots/reading-polish-2026-11-23/before-mobile.jpg)

修改后：

![修改后手机](screenshots/reading-polish-2026-11-23/all-mobile.jpg)

### 其他检查视图

![1440px 全部动态](screenshots/reading-polish-2026-11-23/all-1440.jpg)

![1440px 精选](screenshots/reading-polish-2026-11-23/featured-1440.jpg)

![全部动态错误态](screenshots/reading-polish-2026-11-23/error-desktop.jpg)

![精选错误态](screenshots/reading-polish-2026-11-23/featured-error.jpg)
