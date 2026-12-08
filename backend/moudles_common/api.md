# Controller 接口契约

本文件是当前前后端联调的接口约定。HTTP 入口位于各模块的 `src/controller/`，由模块根 `register_controllers(app)` 注册；前端统一从 `frontend/src/api.js` 调用。

## 通用约定

- 路径使用 `/api/{模块名}`，模块名为单数、小写英文：`user`、`agent`、`source`、`conversation`、`message`、`digest`、`reading`；公共健康检查使用 `health`。路径不带结尾 `/`。
- GET 查询，POST 创建或执行业务动作，PUT 更新完整的可编辑字段，DELETE 删除。当前没有 PATCH、分页参数和后端搜索接口。
- 带请求体的业务接口提交 `Content-Type: application/json`，顶层必须是对象；畸形 JSON、非 JSON 请求体及数组等非对象输入统一返回 400。`POST /api/user/logout` 无需请求体。
- 字段使用 `snake_case`。ID 是服务端生成的不透明字符串，前端不可解析或生成。持久化资源 ID 为 32 字符；文章 ID 仅用于本次清单内关联，不是数据库文章主键。
- 通过 `text_field` 校验的字符串先去除首尾空白，再检查长度；密码保留原始字符。下面的必填字段不能为 null；可选字段的缺省和 null 行为单独注明。未使用的额外字段不会保存。
- 成功响应使用下文的对象或集合字段，不额外包裹 `{code, data}`。错误使用 HTTP 状态码和 `{"message": "可读错误说明"}`；健康检查另外含 `status`。删除成功返回 204，无响应体。
- 系统时间为 UTC ISO 8601 字符串，前端按浏览器当地时区显示；文章发布时间不可用时为 null。
- 分层目标：Controller 负责协议参数、身份上下文、调用服务和输出 JSON；Service 负责业务、归属校验及事务，convert 按白名单输出 VO。VO 使用普通字典/列表，不直接暴露 ORM 实体。清单用例服务和会话流程负责跨模块编排，具体边界见文末。

### 登录与 CSRF

使用同源 Session Cookie。前端先调用 `GET /api/user/me` 获取 `csrf_token`，写请求通过 `X-CSRF-Token` 头提交。注册、登录、退出后使用响应中的新 token。

认证模块以及 `agent/source/conversation/message/reading` 的写请求均要求 CSRF；`digest` 写请求仅在已登录时要求 CSRF。CSRF 在登录和参数校验前检查，因此缺少或无效 token 的受保护写请求先返回 403；token 有效但未登录的私有接口返回 401。其他用户的资源和不存在的资源都返回 404。

| 状态码 | 含义 |
| --- | --- |
| 200 | 查询、更新、登录/退出或清单生成成功 |
| 201 | 注册、创建 Agent/订阅/会话或保存消息对成功 |
| 204 | 删除成功，无响应体 |
| 400 | 参数、JSON 格式不合法，或达到资源数量上限 |
| 401 | 未登录、登录凭据不正确，或匿名生成清单时指定了 Agent |
| 403 | CSRF 校验失败 |
| 404 | 路由或资源不存在，或资源不属于当前用户 |
| 405 | 路径存在但 HTTP 方法不支持 |
| 409 | 用户名/订阅地址重复，或推理期间会话已变化 |
| 413 | 请求体超过 64 KiB |
| 502 | 清单生成时全部信息源失败 |
| 503 | 数据库、模型暂不可用或模型密钥未配置 |

## 用户 user

| 方法 / 路径 | 请求体 | 成功响应 | 登录 |
| --- | --- | --- | --- |
| `GET /api/user/me` | 无 | 200 `{user: UserVO \| null, csrf_token: string}` | 否 |
| `POST /api/user/register` | `{username, password}` | 201 `{user: UserVO, csrf_token: string}` | 否，需 CSRF |
| `POST /api/user/login` | `{username, password}` | 200 `{user: UserVO, csrf_token: string}` | 否，需 CSRF |
| `POST /api/user/logout` | 无 | 200 `{user: null, csrf_token: string}` | 否，需 CSRF |

注册时 username 为 3–32 位英文字母、数字或下划线，统一转小写；password 为 8–128 字符。登录时 username 为 3–32 字符并转小写，password 必须为不超过 128 字符的字符串，凭据不匹配返回 401。注册成功自动登录并创建默认 Agent。`UserVO` 包含 `id: string`、`username: string`，不含密码哈希。

## 智能体 agent

以下接口均需登录，写请求需 CSRF。

| 方法 / 路径 | 请求体 | 成功响应 |
| --- | --- | --- |
| `GET /api/agent` | 无 | 200 `{agents: AgentVO[]}` |
| `POST /api/agent` | `AgentInput` | 201 `{agent: AgentVO}` |
| `PUT /api/agent/{agent_id}` | `AgentInput`，所有字段必填 | 200 `{agent: AgentVO}` |
| `DELETE /api/agent/{agent_id}` | 无 | 204 |

`AgentInput` 字段：`name: string`（1–60）、`provider: string`（`deepseek` 或 `dashscope`）、`model: string`（1–100）、`system_prompt: string`（1–4000）。`AgentVO` 为这些字段加 `id: string`，不含模型密钥。

列表按创建时间升序，最多保存 20 个 Agent；暂无单独详情接口，编辑表单使用列表中的完整 VO。更新或删除 Agent 不改变既有会话的配置快照。

## 订阅源 source

以下接口均需登录，写请求需 CSRF。

| 方法 / 路径 | 请求体 | 成功响应 |
| --- | --- | --- |
| `GET /api/source` | 无 | 200 `{sources: SourceVO[]}` |
| `POST /api/source` | `{name, url}` | 201 `{source: SourceVO}` |
| `PUT /api/source/{source_id}` | `{name, url}`，两项必填 | 200 `{source: SourceVO}` |
| `DELETE /api/source/{source_id}` | 无 | 204 |

`name: string` 长度 1–80，`url: string` 长度 1–2048。URL 必须为不带认证信息的 HTTP(S) 地址，仅支持 80/443 端口，保存前规范化并去掉片段；同一用户地址重复返回 409。保存订阅不表示已成功抓取，抓取时另做公网地址校验。

`SourceVO` 包含 `id/name/url`，均为字符串。列表按创建时间升序，最多保存 50 个源；暂无单独详情接口。OPML 由前端解析，再逐个调用创建接口。

## 会话 conversation

以下接口均需登录，写请求需 CSRF。

| 方法 / 路径 | 请求体 | 成功响应 |
| --- | --- | --- |
| `GET /api/conversation` | 无 | 200 `{conversations: ConversationVO[]}` |
| `POST /api/conversation` | `{agent_id: string}`，必填，长度 1–32 | 201 `{conversation: ConversationVO, messages: []}` |
| `GET /api/conversation/{conversation_id}` | 无 | 200 `{conversation: ConversationVO, messages: MessageVO[]}` |
| `DELETE /api/conversation/{conversation_id}` | 无 | 204，同时删除消息 |

列表按更新时间倒序，仅返回最近 50 条，无 total/page 字段。详情返回该会话全部消息，按消息顺序升序。

`ConversationVO` 字段：`id/title/agent_name/provider/model/updated_at` 均为字符串，`agent_id` 为字符串或 null（原 Agent 已删除）。创建时保存 Agent 配置快照，后续发送消息继续使用快照；首轮成功后根据用户消息更新会话标题。

## 消息 message

`POST /api/message` 需登录和 CSRF。会话 ID 在请求体中传递，路径不携带会话 ID。

```json
{
  "conversation_id": "0123456789abcdef0123456789abcdef",
  "content": "请概括这些资讯的要点"
}
```

两个字段均为必填字符串：`conversation_id` 长度 1–32，`content` 长度 1–6000。前端附带的文章引用作为 content 的普通文本计算在长度内；不单独接受附件字段。

成功返回 201 `{conversation: ConversationVO, messages: MessageVO[]}`。`messages` **只包含本轮两条消息**，顺序为 user、assistant；前端追加到已有列表，完整历史通过会话详情读取。

`MessageVO` 包含 `id: string`、`role: "user" | "assistant"`、`content: string`、`created_at: string`。模型调用成功后一次事务保存整轮；缺少模型密钥、调用失败或保存失败返回 503，不保存半轮消息。推理期间会话被删除或其他请求已推进会话版本时返回 409。

### 会话图与工具注册

ConversationFlow 使用 LangGraph StateGraph 执行 `START → prepare → respond → save → END`。prepare 校验会话归属，读取创建会话时的 Agent 配置快照、有界文本历史和当前用户订阅，并释放读取事务；respond 创建本轮独立的 AgentScope Agent 与 Toolkit；save 调用消息服务，校验版本后原子保存用户消息、最终回复及会话更新。图节点在请求的同一线程异步执行，无 checkpoint、任务调度或自动重试；数据库是会话历史的唯一来源。

所有聊天 Agent 注册以下内置只读工具，暂不提供按 Agent 勾选工具的配置接口：

| 工具 | 参数与行为 |
| --- | --- |
| `list_subscriptions` | 无参数，返回当前用户本轮订阅快照的 ID、名称、URL；没有订阅返回空列表 |
| `read_subscription_articles` | `source_ids` 为上述列表的 1–5 个 ID，`limit` 默认为 10、范围 1–20；不接受模型提供任意 URL，复用受限 RSS/Atom 抓取 |

同一轮累计最多读取五个订阅，重复读取使用本轮缓存，返回按规范化 URL 去重的文章和逐源警告；全部失败返回工具错误，空源返回空文章。仅读取标题、链接和订阅摘要，不抓全文、不新增阅读记录、不保存清单。普通聊天可直接回复，无需采集。模型及工具循环由 AgentScope 管理，最多六次迭代、90 秒超时；工具调用中间状态不写入会话消息，失败说明可作为正常最终回复保存。未获得有效最终回复时整轮不保存。

生成清单的 `read_rss_articles` 工具仍只读取预先采集结果。两个路径的 FunctionTool 返回 AgentScope 2.x ToolChunk，确保模型收到实际 JSON 工具结果。

## 阅读清单 digest

| 方法 / 路径 | 请求体 | 成功响应 | 登录 |
| --- | --- | --- | --- |
| `GET /api/digest/config` | 无 | 200 `DigestConfigVO` | 否 |
| `POST /api/digest` | `DigestInput` | 200 `DigestVO` | 否；已登录需 CSRF |
| `GET /api/digest` | 无 | 200 `{digests: DigestRecordVO[]}` | 是 |
| `GET /api/digest/{digest_id}` | 无 | 200 `DigestVO`，含持久化 id | 是 |
| `DELETE /api/digest/{digest_id}` | 无 | 204 | 是，需 CSRF |

`DigestConfigVO` 包含 `sources: {name: string, url: string}[]`（预设源）、`ai_available: boolean`、`provider: string`、`model: string`、`providers: {deepseek: boolean, dashscope: boolean}`、`max_sources: 5`、`max_articles: 20`。不返回任何密钥。

### 生成请求 DigestInput

| 字段 | 类型 | 必填 / 默认值 | 规则 |
| --- | --- | --- | --- |
| urls | string[] | 非 demo 必填；缺省 `[]` | 非 demo 为 1–5 个，demo 为 0–5 个；每项最多 2048 字符且通过 HTTP(S) URL 校验，规范化去重 |
| limit | integer | 否，默认 10 | 1–20，布尔值无效 |
| mode | string | 否，默认 `feed` | `feed` 为订阅摘要，`ai` 为按阅读需求筛选、排序并生成中文摘要 |
| demo | boolean | 否，默认 false | true 使用内置示例；仍校验显式传入的 urls，采集时不使用它们 |
| agent_id | string 或 null | 否，省略或 null 使用服务端默认配置 | 字符串长度 1–32；指定时要求登录并使用本人的 Agent；非法类型或长度返回 400，不存在或非本人返回 404 |
| requirement | string | 否，默认空字符串 | 去除首尾空白后最多 1000 字；非空仅可用于 ai 模式，feed 模式返回 400 |

除 agent_id 外，可选字段显式传 null 均返回 400。

```json
{
  "urls": ["https://sspai.com/feed"],
  "limit": 10,
  "mode": "feed",
  "demo": false
}
```

### 生成结果 DigestVO

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string，可省略 | 登录后保存成功才返回；匿名结果不包含此字段 |
| title | string | 阅读需求前 80 字；未指定时为资讯阅读清单 |
| task | object | id、status、requirement、requested_mode、started_at、finished_at；成功响应状态为 succeeded，不代表存在任务查询接口 |
| generated_at | string | 生成时间，UTC ISO 8601 |
| mode | `feed` 或 `ai` | 实际摘要方式，AI 失败回退后为 feed |
| demo | boolean | 是否为示例，前端明确标记“示例，非实时新闻” |
| overview | string | 本次清单概览 |
| articles | ArticleVO[] | 最终展示文章，最多 limit 条，可以为空 |
| sources | SourceResultVO[] | 各信息源的采集结果 |
| warnings | string[] | 部分源失败、AI 回退等警告；无警告时为空数组 |

`ArticleVO` 包含字符串字段 `id/title/url/source/feed_summary/summary`、`source_url: string | null`（本次请求使用的订阅地址，示例为 null；旧清单可能缺少此字段）、`published_at: string | null`、`summary_kind: "feed" | "ai"`。

新清单的文章还包含 `item_id: string`、`reason: string`、`score: number | null`、`position: integer`（从 1 开始）。reason 是 AI 入选理由，feed 模式为空；可选评分范围 0–100。按数组及 position 展示模型返回的顺序，不另按 score 重排。历史旧清单可能缺少这些新增字段。

候选集按来源顺序合并、规范化 URL 去重后最多保留 20 篇，每源最多采集 20 篇。limit 是最终清单上限。AI 仅可选择候选文章的无重复子集，每项摘要和理由非空；允许无匹配文章返回空列表。无阅读需求时综合选择重要资讯。输出校验或模型调用失败时整体回退候选集前 limit 篇订阅摘要，并明确未执行偏好筛选；不保留部分 AI 结果、不改写原文标题或链接。

`SourceResultVO` 成功时为 `{url: string, name: string, status: "ok", count: integer}`；失败时为 `{url: string, status: "error", message: string, count: 0}`。count 是源采集条数，不是最终清单中的条数；demo 的源 url 为 `"demo"`。

部分源失败或 AI 调用失败时，仍返回 200、可用结果和 warnings；全部源失败返回 502。所选模型服务未配置而请求 ai 模式时返回 503。登录用户生成结果自动保存，数据库写入失败返回 503；匿名结果不保存。

历史列表按创建时间倒序，返回最近 50 条。`DigestRecordVO` 包含 `id: string`、`overview: string`、`created_at: string`、`count: integer`（文章数）、`demo: boolean`；详情返回完整的 DigestVO。

匿名示例调用：

```bash
curl http://127.0.0.1:5001/api/digest/config
curl -X POST http://127.0.0.1:5001/api/digest \
  -H 'Content-Type: application/json' \
  -d '{"demo":true,"limit":3}'
```

## 阅读记录 reading

以下接口均需登录，写请求需 CSRF。这里的 ID 指用户阅读记录 ID，与清单条目 ID、采集 Article ID 不同。

| 方法 / 路径 | 请求体 | 成功响应 |
| --- | --- | --- |
| `GET /api/reading` | 无 | 200 `{readings: ReadingVO[]}`，按最近阅读时间倒序 |
| `POST /api/reading` | `{title, url, source}` | 200 `{reading: ReadingVO}`，新增或更新同一 URL 的记录 |
| `DELETE /api/reading/{record_id}` | 无 | 204，仅删除本人的阅读记录 |

三个字段均为必填字符串，title 长度 1–500、url 长度 1–2048、source 长度 1–200。URL 使用与订阅相同的 HTTP(S) 规范化规则。同一用户同一规范化 URL 只保留一条记录，再次打开更新服务端 read_at；不同用户相互隔离。响应包含 `id/title/url/source/read_at`，均为字符串，read_at 为 UTC ISO 8601。

前端通过原文链接打开新标签页时记录阅读行为（不代表已读完），等待服务端成功后更新已读列表；示例来源站点不记录。保存失败仍允许打开原文，同时提示记录未保存。时间线、侧边栏阅读数与主页活动使用该记录，不能用生成清单的文章数代替。

阅读记录归属 module_reading，沿用 article_read_records 表及已有数据；此次接口迁移不需要改表。旧 /api/article 路径已移除，不提供兼容别名。不改变已有清单存储。已有数据库运行 `uv run flask --app main init-db` 创建缺失表，或执行 `backend/sql/migration/20261208_article_read_records.sql`；初始化不会清空已有数据。历史清单不自动转换成阅读记录。

## 公共健康检查 health

- `GET /api/health`：200 `{"status":"ok","message":"Sight 后端运行正常"}`，处理函数不查数据库。
- `GET /api/health/db`：检查 MySQL 连接；成功 200，失败 503，返回 `{status: "ok" | "error", message: string}`。

两项均无需登录、无请求体。带已登录 Cookie 的请求仍会先执行公共用户上下文加载。

## 前端调用与实现范围

前端普通请求默认等待 15 秒，消息发送 120 秒，清单生成 180 秒；超时不表示服务端已撤销操作，不自动重放写请求。

资讯页默认标签依次为 Agent、全部和本人已保存的订阅。Agent 展示当前会话的文章引用（含助手 Markdown 链接），未建立会话时展示当前非示例生成清单；全部合并当前清单与会话引用。订阅筛选匹配 source_url 与保存的订阅 URL，不使用来源名称推测。旧清单缺少 source_url 时仍可在全部查看。

当前历史主时间线按设计混排会话与已读文章，阅读清单保留独立标签；混排和搜索在前端完成，不额外提供 history 模块。reading 接口管理用户阅读记录；article 模块只负责采集文章对象，目前没有 HTTP 接口。任务和清单条目模块仍无独立 HTTP 接口，清单仍以 DigestRecord.payload 保存完整结果。

各模块接口及跨模块流程测试位于所属模块 `test/`；公共存储集成与模块边界测试位于 `moudles_common/test/`。

## 模块职责边界

| 模块 | 负责的业务 | 边界 |
| --- | --- | --- |
| user | 账号、认证、当前用户上下文 | 注册时创建默认 Agent 属于跨模块初始化，需与账号创建保持同一事务 |
| agent | 用户的模型选择与提示词配置 | 不等同于 AgentScope 运行时 Agent，不承担所有模型调用 |
| source | 订阅管理、RSS/Atom 抓取和解析 | 采集不直接保存业务数据，不负责生成摘要 |
| conversation | 会话归属、配置快照、历史和 LangGraph 单轮编排 | ConversationFlow 调用消息服务一次事务保存整轮，图不另存会话历史 |
| message | 消息对构造和原子保存 | 当前还更新会话版本、标题和更新时间，不只是消息表 CRUD |
| digest | 清单生成、结果保存与读取 | DigestGenerationService 组织授权、快照、无事务生成和保存；DigestRecord 承载当前合并存储 |
| task | 任务输入快照和状态迁移 | 由清单入口创建并驱动状态；成功快照随清单保存，无独立任务路由或后台调度 |
| article | 不可变采集文章 | parse_feed 调用 build_article；不承载 AI 摘要或用户阅读行为 |
| reading | 用户打开原文的阅读记录 | ReadingRecord 保存本人阅读快照，不表示采集或已读完 |
| digest_item | 入选文章的生成时快照 | 保存标题、链接、摘要、理由、评分与位置；由清单生成过程构造并随清单保存 |
| moudles_common | 数据库生命周期、请求工具、模型适配与文本推理工具 | 不承担业务归属和跨模块业务决策 |

1. **会话与消息共同完成一个事务。** ConversationFlow 组织一轮对话，MessageService.save_turn 原子保存消息对并更新会话版本、标题和时间。双方实体协作通过模块公共入口和延迟导入完成，不拆成独立提交。消息入口仍为 POST /api/message，请求体明确 conversation_id 和 content。
2. **Article、DigestItem 与 ReadingRecord 分工。** Article 保存采集事实；DigestItem 保存入选后的摘要、理由及顺序；ReadingRecord 保存用户打开原文的快照，按用户与 URL 去重，不依赖 Article 外键。历史清单与已读文章不是同一记录。
3. **任务由生成入口触发。** 聊天的订阅工具只读，不创建任务或保存清单；无触发消息关联、定时调度或重试接口。任务依次 pending → running → succeeded/failed，succeeded 表示生成完成。保存失败仍返回 503；失败任务仅在请求中标记，暂不支持查询失败历史。
4. **数据库设计前的保存边界。** 登录成功结果使用领域 Digest.id 作为 DigestRecord.id，payload 中公开结果与私有 generation（version=1、任务配置快照、清单、全部候选 Article、入选 DigestItem）一次提交。API 仅输出白名单公开字段；快照不包含模型密钥。匿名不保存，默认 Agent 与未保存来源的关联 ID 为 null。旧 payload 无需重写仍可读取。当前七张表保持不变，独立任务、文章与条目表及历史迁移属于下一步数据库设计。
