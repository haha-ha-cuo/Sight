# 筛选清单与摘要实现

`module_digest` 负责清单生成、保存和读取。HTTP 入口位于 `src/controller/`；数据库行为在 `src/service/digest_service.py`，公开记录由 `src/convert/digest_convert.py` 转换。

`src/service/generation_service.py` 输入已校验来源列表、条数、模式、演示标志及模型配置，返回 generated_at、实际 mode、demo、overview、articles、sources、warnings。采集解析通过 `module_source` 公共接口调用；请求内文章使用 `module_article.FeedArticle`，转换函数保持原有响应字段。

`src/service/agent_factory.py` 使用 AgentScope 2.x 构造每请求独立的 Agent。只读工具绑定本次采集结果，模型不能指定新的 URL。结构化摘要使用 `src/dto.py` 的 DigestSummary，校验文章 ID 不重复、不缺失、不新增；失败回退订阅摘要。供应商工厂和对话文本推理由 `moudles_common` 提供。

`src/service/digest_builder.py` 对应 T03：输入运行中任务、文章和成功结果，调用 `module_digest_item.build_digest_item`，返回清单、排序条目及任务文章关联，不自行保存。原型 HTTP 仍通过 DigestService 将清单完整结果合并保存到 DigestRecord，尚未接入独立任务与条目表。

测试位于 `test/`；演示数据位于模块根 `demo.xml`。跨模块只从根 `__init__.py` 导入服务、类型或处理函数。详见 [API 约定](../moudles_common/api.md)。
