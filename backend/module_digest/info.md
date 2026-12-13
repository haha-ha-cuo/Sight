# 筛选清单与摘要实现

`module_digest` 负责清单生成、保存和读取。Controller 仅处理参数、身份与 HTTP 映射；`DigestGenerationService` 校验 Agent 归属、匹配本人订阅、创建任务快照，释放数据库读取事务后调用生成过程，最后保存登录用户结果。匿名不保存。

`generate_digest(task, config)` 驱动 pending → running → succeeded/failed。source 采集解析通过 `build_article` 创建不可变 Article；按来源顺序去重并保留最多 20 篇候选。AI 根据 requirement 与 Agent 提示词选择不超过 limit 的子集，保留模型返回顺序，生成摘要、入选理由和可选的 0–100 评分。允许空选择。无阅读需求时综合选择重要资讯；feed 模式按来源顺序取前 limit 篇。

`agent_factory.py` 使用每请求独立的 AgentScope 2.x Agent，工具只返回已采集文章。结构化输出由 DigestSummary 校验：文章 ID 必须来自候选集且不重复、数量不超限、摘要与理由非空。模型或校验失败整体回退订阅摘要，并明确未执行偏好筛选。原始标题、链接、来源及订阅摘要不由模型改写。

`build_digest_objects` 输入运行中任务、全部候选文章及选中结果，调用 `build_digest_item`，返回 Digest 与排序条目。DigestItem 保留生成时标题、链接、摘要、模式、理由、评分及位置。DigestGeneration 聚合任务、清单、候选文章、条目和逐源结果。

`DigestService.save_digest` 以一次事务保存 GenerationTask、TaskSource、全部候选 Article、Digest 和入选 DigestItem。配置或订阅删除时关联置空，快照保留。列表按条目计数，详情按请求顺序及展示位置恢复，仅返回公开字段。删除本人清单时一并删除其任务、来源、文章和条目，保留独立阅读记录。生成失败任务只在请求中标记，保存失败返回 503 并回滚。旧清单需按[存储说明](../moudles_common/info.md)迁移。

测试覆盖选择顺序、空结果、模型回退、来源与 Agent 归属、快照隔离、历史读取及保存失败。演示数据为模块根 demo.xml；只用于演示，不代表实时新闻。详见 [API 约定](../moudles_common/api.md)。
