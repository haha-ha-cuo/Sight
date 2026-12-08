# 公共资源与存储规则

`moudles_common` 管理共享 ORM Base、标识与时间、ServiceError、BaseService、请求参数工具、数据库引擎和 Session、模型工厂及文本推理。它不导入任何业务模块。公共函数从包根显式导出，健康检查通过 `register_controllers(app)` 注册。

业务服务使用注入的 SQLAlchemy Session；HTTP 层调用 `get_service(UserService)` 等创建对应服务。每次请求共用一个 Session，请求结束关闭。数据库异常回滚并返回通用 503，不暴露数据库错误细节。

| 模块 | 实体 / 表 |
| --- | --- |
| module_user | User / users |
| module_agent | AgentProfile / agent_profiles |
| module_conversation | Conversation / conversations |
| module_message | Message / messages |
| module_source | RssSource / rss_sources |
| module_digest | DigestRecord / digest_records |
| module_reading | ReadingRecord / article_read_records |

七张表的字段与已有数据存储方式保持一致，模型分散在对应模块 `src/model.py`。应用装配先导入各业务模块，注册共享 Base 的元数据，再调用初始化入口创建缺失表。`module_task.GenerationTask`、`module_article.Article`、`module_digest.Digest` 和 `module_digest_item.DigestItem` 已接入 HTTP 清单生成流程。它们尚未独立映射表；登录成功结果以 version=1 的领域快照随公开结果一起保存在 DigestRecord.payload，失败任务仅在请求内标记。

开发使用 MySQL，测试使用隔离 SQLite。项目根目录执行 `uv run --project backend python scripts/init_db.py`，或在 backend 执行 `uv run flask --app main init-db`。两者共用 `init_schema`，不清空已有数据，不自动迁移表结构。

密码仅保存哈希。会话保留配置快照，模型调用前结束读取事务，回复成功后保存消息对；并发版本变化返回 409。匿名清单不保存，登录清单及任务、候选文章、条目快照合并保存到 payload，私有快照不进入 API 响应，保存失败返回 503。公开响应由模块 `convert/` 生成，不输出密码哈希、模型凭证或 ORM 状态。

接口与字段见 [API 约定](api.md)，目录与开发规则见 [AGENTS.md](../AGENTS.md)。
