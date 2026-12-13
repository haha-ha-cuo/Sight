# 后端实现说明

后端按类图划分十个业务模块：用户、智能体配置、订阅源、会话、生成任务、文章、对话消息、筛选清单、清单条目和阅读记录。公共资源与独立过程由 `moudles_common` 提供。

每个模块包含 `__init__.py`、`src/`、`test/`。内部 controller 处理 HTTP，service 承担业务与事务，convert 将 DO 转为公开 VO，model 定义数据。跨模块调用只通过根 `__init__.py`，目录与完整约定见 [AGENTS.md](AGENTS.md)。

## 当前实现

- `module_source`：订阅保存、RSS/Atom 采集解析、地址校验与只读工具。
- `module_digest`：并发汇总、去重、按阅读需求筛选排序与摘要、失败回退和清单保存。
- `module_user`、`module_agent`、`module_conversation`、`module_message`：用户认证、配置管理、会话快照、消息对与并发事务。
- `module_article`、`module_task`、`module_digest_item`：负责不可变文章、任务快照与状态迁移、条目摘要和排序。登录用户生成成功后，任务、逐源结果、候选文章、清单和入选条目在同一事务中写入五张表。
- `module_reading`：按用户和规范化地址记录最近打开的原文。可关联已保存清单的文章；删除清单后保留阅读快照。
- `moudles_common`：请求参数工具、数据库生命周期、AgentScope 2.x 模型工厂、文本推理与健康检查。

### 本地启动

开发使用 MySQL 8.0.29+，默认库名 `Sight`。以下初始化步骤适用于新库；旧版七表库请先按[迁移说明](moudles_common/info.md)备份并迁移。

```bash
cd backend
uv sync --locked
cp -n .env.example .env  # 首次配置，不覆盖已有文件
# 配好 MySQL 后创建 11 张表、索引、触发器与存储过程
uv run python ../scripts/init_db.py
uv run flask --app main run --debug --host 127.0.0.1 --port 5001
```

另一个终端运行 `cd frontend && npm ci && npm run dev`，访问 <http://localhost:5173>。

不配置模型密钥时也能抓取 RSS 自带摘要。默认使用 DeepSeek 官方直连：

```dotenv
SIGHT_PROVIDER=deepseek
DEEPSEEK_API_KEY=你的密钥
SIGHT_MODEL=deepseek-flash
```

百炼可设为 `SIGHT_PROVIDER=dashscope`、`DASHSCOPE_API_KEY=你的百炼密钥`、`SIGHT_MODEL=qwen-plus`。两个服务使用各自的 Credential 与 ChatModel，不会因修改模型名就自动切换接口。配置变更后重启后端。

### 格式化与审查

```bash
uv run ruff format .          # 格式化
uv run ruff format --check .  # 检查格式，不修改文件
uv run ruff check .           # 静态检查
uv run python -m unittest discover -s . -v
make check                   # 格式检查 + Ruff + 全部测试
```

Ruff 规则在 `pyproject.toml`，覆盖基础错误、未使用导入、导入排序、Python 现代语法及常见缺陷。测试使用隔离 SQLite 库，不连接本机 MySQL 或外部模型；AgentScope 工具循环测试仅替换模型响应。

### 当前边界

- 已加入注册登录、Agent 管理、对话历史、订阅与阅读记录保存。未登录时仍可匿名阅读，但不保存结果。
- 暂不实现密码重置、邮件验证和定时任务；仅用于本地原型。
- 单次最多 5 个订阅地址，最终最多展示 20 篇。按源顺序读取，按规范化原文链接去重；候选集最多 20 篇，AI 可选取子集并排序，附入选理由及可选评分；没有语义去重。
- 只处理订阅标题和摘要，不抓取文章全文；AI 失败时保留订阅摘要并返回警告。
- 仅用于本机开发，默认绑定 `127.0.0.1`。采集请求限制响应大小、超时和重定向次数，拒绝本机与内网目标；兼容透明代理的 Fake-IP DNS。不是可直接公开部署的抓取代理。
- “查看示例”使用 `module_digest/demo.xml` 的内置演示条目，不代表实时新闻。

接口示例见 [API 约定](moudles_common/api.md)。模型适配依据 [AgentScope 2.x 文档](https://docs.agentscope.io/latest/en/building-blocks/agent/overview) 和 [DeepSeek 官方接口说明](https://api-docs.deepseek.com/quick_start/agent_integrations/)。

## 第二阶段演示

1. 点击右上角“登录 / 注册”，注册账号并获得默认资讯助手。
2. 在“Agent 管理”添加或编辑模型、名称与系统提示词。
3. 在“对话”选择 Agent 并新建会话，发送消息；刷新后从历史列表重新打开。
4. 在“RSS 阅读”保存订阅，选择阅读 Agent 并生成清单。
5. 在历史的清单标签重新打开已保存清单并导出 Markdown；主时间线混排会话与打开过的文章。
6. 点击设置入口切换明暗主题和界面语言，偏好保存在当前浏览器。

建库建表见 [脚本说明](../scripts/README.md)，表结构与保存规则见 [数据库说明](moudles_common/info.md)。会话签名密钥默认生成到已忽略的 `instance/session.key`，重启后仍有效；可通过 `SIGHT_SECRET_KEY` 指定。`make check` 同时检查后端与 scripts 文件夹。
