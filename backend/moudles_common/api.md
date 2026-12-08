# API 与响应约定

HTTP 入口分布在各业务模块的 `src/controller/`，由模块根 `register_controllers(app)` 注册。用户模块负责认证与 CSRF，公共模块负责健康检查。接口路径及响应保持以下约定。

接口路径使用 `/api/{模块名}`，模块名使用单数，如 `user`、`agent` 和 `digest`。消息写入使用 `/api/message/{会话 ID}`，会话详情包含该会话的有序消息。

controller 通过 `moudles_common.get_service(具体服务类)` 注入请求级数据库会话，业务服务处理归属、查询和事务；`convert` 函数按字段白名单生成 VO。摘要入口调用智能体配置服务、摘要编排及清单存储服务；消息入口准备会话历史、调用文本推理后原子保存消息对。

| 接口 | 用途 |
| --- | --- |
| `GET /api/health` | 应用健康检查，无需数据库 |
| `GET /api/digest/config` | 预设源、模型名称、provider 和 AI 是否可用；不返回密钥 |
| `POST /api/digest` | 生成阅读清单，登录后自动保存，匿名时不保存 |
| `GET /api/health/db` | MySQL 连接检查 |

```json
{
  "urls": ["https://sspai.com/feed"],
  "limit": 10,
  "mode": "feed",
  "demo": false
}
```

`urls` 最多 5 个，`limit` 是 1–20 的整数，`mode` 为 `feed`（订阅摘要）或 `ai`（AI 中文摘要）。`demo=true` 可省略 urls，使用内置示例；前端示例按钮固定使用 feed 模式。

返回 `generated_at`、实际 `mode`、`demo`、`overview`、`articles`、`sources`、`warnings`。文章包含 `id/title/url/source/published_at/feed_summary/summary/summary_kind`。时间为 UTC ISO 8601，页面按浏览器当地时区展示。

参数错误返回 400，全部源失败返回 502，所选模型服务未配置返回 503。部分源失败或模型失败时仍返回 200 和可用文章，同时附上 warnings。AI 失败后的实际 mode 为 feed。

```bash
curl http://127.0.0.1:5001/api/digest/config
curl -X POST http://127.0.0.1:5001/api/digest \
  -H 'Content-Type: application/json' \
  -d '{"demo":true,"limit":3}'
```

## 账号与个人工作台

| 方法 / 路径 | 用途 |
| --- | --- |
| `GET /api/user/me` | 当前 user 与 csrf_token；未登录时 user 为 null |
| `POST /api/user/register` | username / password，注册并自动登录 |
| `POST /api/user/login` | 用户名密码登录 |
| `POST /api/user/logout` | 注销登录 |
| `GET /api/agent` | 本人的 Agent 列表 |
| `POST /api/agent` | 新建 Agent：name / provider / model / system_prompt |
| `PUT /api/agent/{id}` | 修改本人的 Agent |
| `DELETE /api/agent/{id}` | 删除 Agent，保留原有会话配置快照 |
| `GET /api/conversation` | 本人最近 50 段对话 |
| `POST /api/conversation` | 根据 agent_id 创建会话 |
| `GET /api/conversation/{id}` | 会话及有序消息 |
| `POST /api/message/{id}` | 提交 content，成功后保存本轮两条消息 |
| `DELETE /api/conversation/{id}` | 删除会话及消息 |
| `GET /api/source` | 本人的订阅列表 |
| `POST /api/source` | 保存 name / url，重复地址返回 409 |
| `PUT /api/source/{id}` | 修改本人订阅的名称和 RSS 地址 |
| `DELETE /api/source/{id}` | 删除本人订阅 |
| `GET /api/digest` | 本人最近 50 份阅读记录 |
| `GET /api/digest/{id}` | 读取完整清单 |
| `DELETE /api/digest/{id}` | 删除阅读记录 |

私有接口需登录，其他用户的记录 ID 返回 404。认证与私有写接口需先调用 `/api/user/me` 获取 token，再通过 `X-CSRF-Token` 头提交；登录和注销会轮换 token。用户名为 3–32 位字母、数字或下划线并统一转小写；密码为 8–128 字符。接口不返回密码哈希或模型密钥。

登录后 `POST /api/digest` 可附 `agent_id`，使用本人的 Agent 模型和阅读偏好；返回结果增加持久化记录的 `id`。数据库写入失败返回 503，不将未保存的结果标记为已保存。聊天模型失败返回 503 且不保存本轮消息；并发会话更新返回 409。

各模块测试及其负责的跨模块接口流程测试均位于本模块 `test/`；公共存储集成测试、模块边界检查及共享测试准备代码位于 `moudles_common/test/`。
