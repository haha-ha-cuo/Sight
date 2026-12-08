# Sight 前端工程规范

本文件适用于 `frontend/` 及其子目录。除特别说明外，路径均相对于 `frontend/`。新增与修改代码遵守本规范；存量代码随相关功能调整逐步整理，不为满足目录示例进行整站重写。

## 参考依据与适用范围

2026-12-07 核对了以下 GitHub 工程的实际目录、源码与配置。本规范借鉴其工程组织方式，具体命名、接口语义和实施范围由 Sight 自身确定。

| 参考工程与文件 | 观察到的实践 | Sight 采用方式 |
| --- | --- | --- |
| [Vben Admin 应用目录](https://github.com/vbenjs/vue-vben-admin/tree/main/apps/web-ele/src) | 应用内区分 `views`、`layouts`、`api`、`store` 等职责 | 按页面、组件、请求和状态分工；目录有实际职责时才创建 |
| [Vben Admin 请求入口](https://github.com/vbenjs/vue-vben-admin/blob/main/apps/web-ele/src/api/request.ts) | 集中处理请求头、响应与认证失败 | 复用统一请求入口，但采用 Sight 的 Cookie/CSRF 和 HTTP 状态码契约 |
| [Vben Admin 工程规范](https://github.com/vbenjs/vue-vben-admin/blob/main/docs/src/en/guide/project/standard.md) | 格式化、脚本检查、样式检查各有明确配置和命令 | 统一命令与规则来源；不照搬其 Monorepo 和整套工具链 |
| [Element Plus 组件目录](https://github.com/element-plus/element-plus/tree/dev/packages/components/button)与[公共包目录](https://github.com/element-plus/element-plus/tree/dev/packages) | 组件实现、测试与公共 hooks、工具、主题分工明确 | 组件就近组织测试，共享逻辑与全局样式有明确归属 |
| [Element Plus package.json](https://github.com/element-plus/element-plus/blob/dev/package.json)与[贡献规范](https://github.com/element-plus/element-plus/blob/dev/.github/CONTRIBUTING.en-US.md) | 使用 ESLint、Prettier、Vitest，并要求规范提交与构建验证 | 采用相应检查职责和提交格式；工具接入状态见下文 |

以上链接跟随上游分支变化。后续升级工具时重新核对兼容性，不将上游最新依赖版本直接复制进本项目。

## 技术基线与协作

- 当前基线为 Vue 3、Composition API、JavaScript、ES Modules、Vite 和原生 CSS；依赖版本以 `package.json`、`package-lock.json` 为准。
- 使用 npm 管理依赖；首次安装和 CI 使用 `npm ci`，增删依赖使用 `npm install` / `npm uninstall`，同步提交声明与锁文件。不混入 pnpm、Yarn 或 Bun 锁文件。
- 沿用根 README 的 Node.js 环境要求；升级 Vite 或 Node.js 时同步核对依赖的 `engines`、开发环境和 CI 环境。
- 仅在明确需求下引入 TypeScript、Vue Router、Pinia、组件库或 CSS 框架。需要可分享 URL、浏览器前进后退时引入路由；出现跨页面复杂状态管理需求时再评估 Pinia。
- 中文用于注释、界面文案和变更说明；标识符使用清晰英文。注释解释职责、约束和原因，不记录修改过程。
- 开始工作前检查工作区与暂存区，保留已有修改。变更聚焦当前任务，不夹带无关重命名、全库格式化或依赖升级。
- 新增依赖前检查现有工具与浏览器能力，说明具体用途；不为简单请求、日期展示或少量数组处理引入整套依赖。
- 不提交 `node_modules/`、`dist/`、测试产物、真实凭证或本地环境文件。不增加无消费者的抽象层、兼容转发文件或空目录。

## 目录与依赖边界

当前入口为 `src/main.js`，页面主要位于 `src/App.vue` 和 `src/components/AccountWorkspace.vue`，请求与认证状态位于 `src/api.js`，样式位于 `src/style.css`。以下是逐步拆分时的目标组织方式，未列出的目录不代表已经存在：

```text
src/
├── main.js                    # 应用创建、全局样式与插件注册
├── App.vue                    # 应用壳、顶层布局和视图装配
├── views/
│   ├── reading/               # RSS 配置、阅读清单与页面专用组件
│   ├── agents/                # Agent 管理
│   ├── conversations/         # 对话与历史消息
│   └── history/               # 阅读记录
├── components/                # 跨页面复用的展示与交互组件
├── composables/               # 可复用的响应式状态与交互逻辑
├── api/
│   ├── request.js             # 统一传输、序列化、超时和错误处理
│   ├── auth.js                # 登录、注册、当前用户、退出接口
│   ├── agents.js              # Agent 接口
│   ├── sources.js             # 订阅接口
│   ├── conversations.js       # 会话与消息接口
│   └── digests.js             # 清单生成与记录接口
├── stores/                    # 确实跨页面共享的状态，不等同于必须安装 Pinia
├── utils/                     # 无 Vue、网络和业务状态依赖的纯函数
├── assets/                    # 经构建处理的静态资源
└── style.css                  # 全局变量、基础样式与共享样式入口
```

- 页面目录内使用 `ReadingView.vue`、`AgentList.vue` 等职责明确的名称；仅当前页面使用的组件、composable 和辅助函数留在该页面目录。
- `main.js` 不承载业务逻辑。`App.vue` 负责装配，不继续累积订阅管理、对话编辑、导出等独立业务过程。
- 页面负责业务编排，组件负责展示与交互，composable 负责需要复用或独立维护的响应式过程，API 模块负责请求契约，纯函数负责确定性转换。
- 通用展示组件通过 props 接收数据、通过事件报告操作，不直接调用业务 API 或读取账号状态。页面和业务容器可以调用 API；复杂流程再提取 composable，不强制每次请求经过额外一层。
- `api/` 不导入页面或 UI 组件；`utils/` 不导入页面、store 或 API。状态与请求协作须避免循环导入，可通过初始化配置或回调传入凭证读取、会话失效处理。
- 不同页面不直接引用对方内部组件或状态。确有共享需求时将职责提取到公共目录，跨页面协调交给应用装配层或共享状态。
- `stores/` 只保存需要共享的数据；表单、弹窗开关和单页列表优先留在所属页面。共享状态的写操作通过明确函数完成。
- 不照搬后端十个业务对象建立十套前端模块；前端以用户任务和页面边界组织。
- 迁移 `src/api.js` 时，在同一变更内更新所有调用方并删除旧实现；不同时保留 `api.js` 和含糊的 `api/index.js` 导入入口。未迁移前继续复用现有 `api()`。
- 没有配置路径别名时使用明确的相对导入；引入别名须同步 Vite、编辑器和测试配置。禁止循环依赖和为聚合而建立的多层 `index.js` 转发。

## 命名与代码风格

| 对象 | 规则 | 示例 |
| --- | --- | --- |
| Vue 组件文件、模板组件名 | PascalCase，多词表达职责 | `AuthPanel.vue`、`<DigestCard />` |
| 普通 JS 文件、目录 | kebab-case，单词可直接使用 | `format-time.js`、`reading/` |
| composable 文件与导出函数 | `use` + PascalCase | `useConversation.js`、`useConversation()` |
| 变量、函数、props | camelCase | `selectedAgentId`、`loadSources()` |
| 布尔值 | 使用判断语义 | `isLoading`、`hasResults`、`canSubmit` |
| 固定常量 | UPPER_SNAKE_CASE | `CHAT_TIMEOUT_MS` |
| 自定义事件、模板 prop 属性 | kebab-case | `open-digest`、`:agent-id` |
| CSS 类 | kebab-case，包含组件或业务语义 | `digest-card`、`chat-message` |

- JS 使用两空格缩进、单引号、默认不写分号，多行对象与数组保留尾逗号；HTML 属性使用双引号。文件以换行结尾。工具接入后由统一格式化配置执行，不依赖各人的编辑器设置。
- 默认使用 `const`，需要重新赋值时使用 `let`，不使用 `var`；异步流程优先 `async/await`。
- 不将多个语句、完整表单或复杂控制分支压在同一行。较长标签每行一个属性，复杂模板表达式移入 `computed` 或具名函数。
- 导入按第三方依赖、项目公共模块、当前目录模块分组。普通 JS 模块使用具名导出，Vue 单文件组件和工具配置遵循框架约定。
- 函数名称表达动作与对象，如 `createConversation`、`deleteSource`；集合用复数，ID 与对象区分，如 `selectedAgentId` 与 `selectedAgent`。
- 存在单位歧义的数值注明单位，如 `timeoutMs`。API 字段保留后端契约的 `snake_case`，不进行无必要的全量键名转换；前端新增局部变量使用 camelCase。
- 对复杂接口参数、返回值和共享函数使用 JSDoc 说明结构与可空性。不要给每个简单变量增加重复注释，也不在 `.js` 文件中混入 TypeScript 语法。

## Vue 组件与状态

- 新组件使用 `<script setup>`，单文件顺序为 script、template、style。组件专属样式使用 `<style scoped>`。
- props 显式声明类型、必要性及有业务意义的默认值；事件用 `defineEmits` 声明。禁止修改 props 及其嵌套对象；编辑表单复制所需字段，通过事件或保存结果更新上层。
- 默认用 `ref` 管理局部状态；`reactive` 用于具有明确整体语义的对象。避免解构响应式对象导致状态失联。
- 派生值使用 `computed`；`watch` 用于请求、持久化等副作用，不用于同步本可计算得出的副本。不要同时保存原列表、筛选列表、计数等可推导状态。
- 列表使用稳定业务 ID 作为 `key`；可删除、排序的列表不使用数组索引。不要在同一元素上组合 `v-if` 与 `v-for`。
- composable 以 `useXxx` 命名，明确输入、返回状态和动作；普通工具函数不加 `use` 前缀。模块导入时不自动发请求。
- 定时器、事件监听、对象 URL 和主动请求在相应生命周期结束时清理；手动取消请求与超时错误区分处理。
- 拆分依据是独立职责、复用和可测试性，不以固定行数机械拆分。避免用大量布尔 props 将多个无关页面装进一个组件。

## 请求、认证与异步行为

- 所有后端请求经过统一入口；页面、组件和 composable 不另写 `fetch` 或另一套 HTTP 客户端。业务 API 函数集中声明路径、方法和请求体，如 `createDigest(payload, options)`。
- 继续使用相对 `/api` 地址、`credentials: 'same-origin'`、JSON 请求体和 `X-CSRF-Token`。开发代理位于 `vite.config.js`；生产部署须配置相应反向代理，不把本机后端地址写入业务组件。
- 按现有后端对象读取响应，如 `agents`、`conversations`、`digests`；不假定所有响应均有 `{ code, data }` 外壳。HTTP 错误读取后端 `message`，204 不尝试解析 JSON。
- 请求层负责网络、超时、响应解析和错误归一化；交互层负责在操作附近展示错误，避免请求层弹窗与页面提示重复。错误处理不得把失败伪装成成功的空数组。
- 修改请求封装时保留可判断的错误种类与 HTTP 状态码；当前 `api()` 主要提供消息，不能假设它已暴露 `error.status`。非 JSON 响应与连接中断应给出可理解的信息。
- 401 使会话失效并清除账号相关状态；403 按后端提示处理 CSRF 或权限问题；409 提示数据冲突并允许重新加载，不自动重放写请求。
- 登录与注册前等待会话初始化取得 CSRF token；登录、注册和退出后更新用户与 token。密码、会话凭证、聊天记录不写入 `localStorage`，模型密钥只由后端持有。
- 账号切换、退出和会话失效时清理个人数据；请求返回前核对当前用户或会话。快速切换会话、筛选条件时采用请求取消或序号校验，旧响应不得覆盖新状态。
- 每个独立操作维护自己的 pending、error 和结果状态；在 `finally` 中恢复状态。提交期间禁用相应按钮，处理可能重复进入的提交入口，避免重复创建记录或发送消息。
- 仅无依赖的请求并行执行；需要部分成功的界面分别处理结果，避免一项失败让所有成功数据丢失。
- 当前普通请求默认 15 秒、对话请求 120 秒、生成清单 180 秒。修改时按业务场景集中定义并检查后端时限；不自动重试非幂等写请求。取消等待或超时不等于后端事务已撤销。
- 前端校验服务于交互体验，身份、资源归属和业务约束由后端保证。只在真实输入边界处理错误，不为内部明确契约叠加无依据的兜底和静默容错。

## Sight 业务约束

- 保留匿名阅读路径；匿名结果不标记为已保存。登录结果也只有收到后端保存成功的依据后才展示“已保存”。
- 当前最多 5 个信息源、最多 20 篇结果；调整限制时同步配置接口、前后端校验和界面文案。
- `demo` 数据明确显示“示例，非实时新闻”；摘要方式按实际 `mode` 与条目的 `summary_kind` 显示，AI 回退后不得仍标记 AI 成功。
- 部分源失败时展示已有结果和 warnings；空清单、无搜索结果、请求失败分别提示。
- Agent 修改只影响后续新对话，已有对话使用创建时的配置快照。对话内容以服务端确认结果为准；发送失败保留输入，不伪造已保存消息。
- RSS、模型输出和用户文本均视为不可信内容，默认使用文本插值，不直接交给 `v-html`。如确需 HTML/Markdown 渲染，须使用明确的清洗方案并校验外链协议。
- 外部文章链接仅允许预期的 HTTP/HTTPS 地址，新窗口链接加 `rel="noopener noreferrer"`。Markdown 导出保留示例、来源、警告及摘要类别，转义特殊文本并释放下载用的对象 URL。

## 样式、交互与可访问性

- 全局样式仅承载基础元素、设计变量与跨页面共享样式；页面和组件样式就近维护。沿用当前颜色与排版体系，共享颜色、间距、圆角逐步提取为 CSS 变量。
- 优先使用 Flex/Grid、内容自适应和现有断点；避免依赖绝对定位拼整页。不用 `!important` 掩盖样式归属问题，不在组件 scoped 样式中任意穿透其他组件。
- 表单具有关联的 label；操作用 button、导航用链接，表单内非提交按钮明确 `type="button"`。图标按钮有可访问名称，键盘焦点始终可见。
- 请求过程有可感知的状态，错误使用合适的 `role="alert"`，进度或结果使用 `role="status"`；状态不能仅依赖颜色表达。
- 弹窗支持键盘关闭、合理的焦点进入与返回；删除记录等不可撤销操作明确告知对象和后果。
- 涉及布局改动时检查至少 320px 窄屏与桌面宽度，覆盖长标题、长 URL、空状态和加载状态；页面无意外横向溢出，主要操作可通过键盘完成。
- 性能优化以具体瓶颈为依据。页面只加载当前任务需要的数据，不为了“优化”引入无使用场景的缓存、虚拟列表或手动分包。

## 工程检查与测试

当前 `package.json` 只有 `dev`、`build`、`preview`，尚未配置 lint、格式化或自动化测试。本节明确当前可执行项和后续接入要求；不能将待接入命令报告为已经通过。

当前可执行命令：

```bash
# 在 frontend/ 下执行
npm ci
npm run dev
npm run build
npm run preview
```

- 业务或构建配置变更至少通过 `npm run build`，再人工验证受影响流程；构建成功不能代替行为验证。纯文档修改检查内容、路径和命令一致性即可。
- 后续接入工程工具时采用 ESLint + `eslint-plugin-vue` 负责 JS/Vue 正确性，Prettier 负责格式；关闭相互冲突的格式规则。Stylelint 在需要统一样式检查时接入。
- 自动化测试接入时使用 Vitest；组件行为测试配合 Vue Test Utils。端到端流程确有维护需求时再引入 Playwright。
- 工具配置、开发依赖、锁文件、npm scripts 和 CI 必须在同一工具接入变更中落地。配置需区分浏览器与 Node.js 环境，并忽略构建产物和依赖目录。

| 待接入命令 | 约定职责 |
| --- | --- |
| `npm run format` | 写入格式化结果 |
| `npm run format:check` | 只读检查格式 |
| `npm run lint` | 只读检查 JS/Vue，接入后也包括约定的 CSS 检查 |
| `npm run lint:fix` | 执行可自动修复的检查 |
| `npm run test` | 单次运行自动化测试，供 CI 使用 |
| `npm run test:watch` | 本地交互式测试 |
| `npm run check` | 顺序执行 format:check、lint、test、build，任一步失败即失败 |

- 测试围绕复杂逻辑、易回归行为和真实缺陷编写；不为简单静态展示、文案或样式修改增加机械测试，不设置脱离需求的覆盖率门槛。
- 单元与组件测试放在被测模块附近的 `__tests__/`，文件命名 `*.test.js`；断言用户可观察行为与返回结果，不绑定内部变量或整页快照。
- 优先覆盖请求错误处理、账号切换后的过期响应、对话切换竞态、重复提交、筛选与 Markdown 导出等实际风险；mock 网络边界，不访问真实模型、数据库或公共 RSS。
- 登录、生成、对话、历史记录相关变更人工验证对应主路径和失败路径。记录真实运行的检查、结果与未覆盖范围；缺少工具或后端环境时明确说明。
- CI 接入后使用锁文件安装，运行统一 `check`；Git hooks 只能辅助本地反馈，不能替代 CI，也不能以关闭检查作为常规修复方式。

## 提交与交付

- 提交采用 `type(scope): 中文动词短句`，例如 `feat(frontend): 增加阅读记录筛选`、`fix(auth): 清理退出后的个人数据`。常用 type 为 `feat`、`fix`、`refactor`、`style`、`test`、`docs`、`chore`、`ci`。
- 每个提交围绕一个可审查目的；功能改动与大范围格式化分开。未获提交或推送任务时，完成工作区修改即可。
- PR 说明实际问题、变更后的行为和验证结果。涉及 UI 的变更附相应界面证据，接口变更说明联调影响；不得将设计中的目录或工具描述为已上线能力。
- 交付前确认：调用方同步更新、无残留调试代码、错误与加载状态完整、账号数据不会串用、受影响检查已执行。
