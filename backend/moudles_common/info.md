# 公共资源与存储规则

`moudles_common` 管理共享 ORM Base、标识与时间、ServiceError、BaseService、请求参数工具、数据库引擎和 Session、模型工厂及文本推理。它不导入任何业务模块。公共函数从包根显式导出，健康检查通过 `register_controllers(app)` 注册。

业务服务使用注入的 SQLAlchemy Session；HTTP 层调用 `get_service(UserService)` 等创建对应服务。每次请求共用一个 Session，请求结束关闭。数据库异常回滚并返回通用 503，不暴露数据库错误细节。

| 模块 | 实体 / 表 |
| --- | --- |
| module_user | User / User |
| module_agent | AgentProfile / AgentProfile |
| module_conversation | Conversation / Conversation |
| module_message | Message / Message |
| module_source | RssSource / RssSource |
| module_task | TaskRecord / GenerationTask，TaskSource / TaskSource |
| module_article | ArticleRecord / Article |
| module_digest | Digest / Digest |
| module_digest_item | DigestItem / DigestItem |
| module_reading | ReadingRecord / ReadingRecord |

模型位于各模块 `src/model.py`，Python 属性映射到[数据库设计](../../docs/数据库设计.md)的中文列。MySQL 使用函数索引按用户和完整规范化 URL 的 SHA-256 去重订阅与阅读记录；SQLite 直接索引用户和地址。任务来源按请求顺序存储，成功时保留采集到的源名称，失败时保留请求名称和错误。MySQL 触发器检查清单与任务的归属、完成状态和示例标记，并调用 `CheckDigestItem` 验证条目来自同一任务且位置不超过上限。

新库使用 MySQL 8.0.29+。项目根目录执行 `uv run --project backend python scripts/init_db.py`，或在 backend 执行 `uv run flask --app main init-db`。两者都通过 `init_schema` 执行 `sql/create/` 下的建表和完整性脚本，需建库、建表、创建存储过程和触发器权限。测试使用隔离 SQLite 和共享 Base 元数据。

旧版七表库需显式迁移。暂停写入并备份，确保旧表在 `sight_legacy` 中，新目标库名 `Sight` 可用。在不区分大小写的 MySQL 上，`sight` 与 `Sight` 是同一个库，不能用大小写区分新旧库。若旧库名称不同，按[迁移脚本](../sql/migration/20261212_digest_schema.sql)说明替换源库前缀。从项目根目录执行：

```bash
mysql -u root -p -e 'CREATE DATABASE Sight CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'
mysql -u root -p Sight < backend/sql/create/01_schema.sql
mysql -u root -p Sight < backend/sql/create/02_integrity.sql
mysql -u root -p Sight < backend/sql/migration/20261212_digest_schema.sql
```

迁移保留旧库，复制账号、配置、订阅、会话、消息和阅读记录，拆分清单的公开结果及 version=1 快照。仅含公开结果的清单只能还原入选文章；新文章编号按清单隔离，原清单编号不变。核对记录后将 `backend/.env` 的 `MYSQL_DATABASE` 设为目标库并重启。

密码仅保存哈希。会话保留配置快照，模型调用前结束读取事务，回复成功后保存消息对；并发版本变化返回 409。匿名清单不保存，登录成功结果一次提交，失败任务仅在请求内标记。保存失败回滚并返回 503。公开响应由模块 `convert/` 生成，不输出密码哈希、模型凭证或 ORM 状态。

接口与字段见 [API 约定](api.md)，目录与开发规则见 [AGENTS.md](../AGENTS.md)。
