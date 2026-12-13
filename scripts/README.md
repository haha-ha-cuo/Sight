# 数据库脚本

新库使用 MySQL 8.0.29+。在 `backend/.env` 配置 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD` 和 `MYSQL_DATABASE=Sight`，然后在项目根目录执行：

```bash
uv sync --project backend --locked
uv run --project backend python scripts/init_db.py
```

也可在 `backend/` 下执行 `uv run flask --app main init-db`。两个入口共用 `init_schema`，按顺序执行：

1. [01_schema.sql](../backend/sql/create/01_schema.sql)：创建 11 张业务表及主外键、唯一约束、检查约束和索引。
2. [02_integrity.sql](../backend/sql/create/02_integrity.sql)：创建 3 个触发器和 `CheckDigestItem` 存储过程，校验清单归属、任务状态、文章来源和展示位置。

重复初始化保留已有数据，不改写已存在的表结构。检测到旧版 `users` 表时，初始化会停止并提示迁移。请先暂停写入、备份，再按[七表迁移说明](../backend/moudles_common/info.md)执行[迁移脚本](../backend/sql/migration/20261212_digest_schema.sql)，核对数据后再切换连接。
