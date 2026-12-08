"""为一轮会话绑定用户订阅快照，工具只读且不持有数据库连接。"""

import asyncio
import json

from agentscope.message import TextBlock
from agentscope.permission import PermissionBehavior, PermissionDecision
from agentscope.tool import FunctionTool, ToolChunk

from module_article import feed_article_to_vo

from .feed_service import FeedError, fetch_feed


def _response(data, *, error=False):
    return ToolChunk(
        content=[TextBlock(text=json.dumps(data, ensure_ascii=False))],
        state="error" if error else "success",
    )


class SubscriptionTools:
    """每轮最多读取五个已授权订阅，同轮重复读取复用结果。"""

    def __init__(self, sources: list[dict]):
        self.sources = {source["id"]: dict(source) for source in sources}
        self.cache = {}
        self.lock = asyncio.Lock()

    async def list_subscriptions(self) -> ToolChunk:
        """列出当前用户已保存的订阅 ID、名称和地址，供选择要读取的订阅。"""
        return _response({"sources": list(self.sources.values())})

    async def read_subscription_articles(self, source_ids: list[str], limit: int = 10) -> ToolChunk:
        """读取指定订阅的最新 RSS/Atom 条目，返回标题、链接和订阅摘要，不是全文。

        Args:
            source_ids: list_subscriptions 返回的订阅 ID，最多五个，不能传入 URL。
            limit: 返回文章上限，1 至 20。
        """
        if (
            not isinstance(source_ids, list)
            or not 1 <= len(source_ids) <= 5
            or any(not isinstance(id, str) or id not in self.sources for id in source_ids)
            or type(limit) is not int
            or not 1 <= limit <= 20
        ):
            return _response({"message": "请选择 1–5 个本人订阅 ID，文章上限为 1–20。"}, error=True)
        ids = list(dict.fromkeys(source_ids))
        async with self.lock:
            missing = [id for id in ids if id not in self.cache]
            if len(self.cache) + len(missing) > 5:
                return _response({"message": "本轮最多读取五个订阅，请在下一轮继续。"}, error=True)

            async def collect(id):
                try:
                    _, articles = await fetch_feed(self.sources[id]["url"], 20)
                    return [
                        {**feed_article_to_vo(article), "source_url": self.sources[id]["url"]}
                        for article in articles
                    ]
                except FeedError as exc:
                    return str(exc)

            results = await asyncio.gather(*(collect(id) for id in missing))
            self.cache.update(zip(missing, results, strict=True))
            articles, warnings, seen = [], [], set()
            for id in ids:
                result = self.cache[id]
                if isinstance(result, str):
                    warnings.append({"source_id": id, "message": result})
                    continue
                for article in result:
                    if article["url"] not in seen:
                        seen.add(article["url"])
                        articles.append(article)
            return _response(
                {"articles": articles[:limit], "warnings": warnings},
                error=all(isinstance(self.cache[id], str) for id in ids),
            )

    def tools(self) -> list[FunctionTool]:
        return [
            FunctionTool(
                function,
                is_read_only=True,
                permission=PermissionDecision(
                    behavior=PermissionBehavior.ALLOW,
                    message="仅查看本人订阅并读取其公开 RSS/Atom 条目",
                ),
            )
            for function in (self.list_subscriptions, self.read_subscription_articles)
        ]
