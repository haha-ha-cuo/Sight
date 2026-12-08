import json
import unittest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from module_article import Article
from module_source import FeedError, SubscriptionTools


def payload(response):
    return json.loads(response.content[0].text)


class SubscriptionToolTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sources = [
            {"id": str(i), "name": f"来源{i}", "url": f"https://example.com/feed/{i}"}
            for i in range(6)
        ]
        self.tools = SubscriptionTools(self.sources)
        self.article = Article(
            id="article-1",
            title="测试文章",
            url="https://example.com/article",
            source="来源",
            published_at=None,
            feed_summary="摘要",
            source_id=None,
            source_url=None,
            collected_at=datetime.now(UTC),
        )

    async def test_rejects_unknown_sources_urls_and_excessive_limits_without_fetching(self):
        with patch("module_source.src.service.subscription_tools.fetch_feed") as fetch:
            for ids, limit in [
                ([], 10),
                (["other-user-source"], 10),
                (["https://example.com/feed/0"], 10),
                (["0"], 21),
            ]:
                with self.subTest(ids=ids, limit=limit):
                    result = await self.tools.read_subscription_articles(ids, limit)
                    self.assertEqual(result.state, "error")
            fetch.assert_not_called()

    async def test_partial_failure_deduplicates_and_caches_with_round_budget(self):
        fetch = AsyncMock(
            side_effect=[
                ("来源", [self.article]),
                FeedError("源不可用"),
                ("来源", [self.article]),
                ("空源", []),
                ("空源", []),
            ]
        )
        with patch("module_source.src.service.subscription_tools.fetch_feed", fetch):
            result = await self.tools.read_subscription_articles(["0", "1", "2"])
            self.assertEqual(result.state, "success")
            data = payload(result)
            self.assertEqual(len(data["articles"]), 1)
            self.assertEqual(data["articles"][0]["source_url"], self.sources[0]["url"])
            self.assertEqual(data["warnings"], [{"source_id": "1", "message": "源不可用"}])
            await self.tools.read_subscription_articles(["0", "1"])
            self.assertEqual(fetch.await_count, 3)
            await self.tools.read_subscription_articles(["3", "4"])
            rejected = await self.tools.read_subscription_articles(["5"])
            self.assertEqual(rejected.state, "error")
            self.assertEqual(fetch.await_count, 5)

    async def test_empty_sources_and_total_failure_are_explicit(self):
        empty = SubscriptionTools([])
        self.assertEqual(payload(await empty.list_subscriptions()), {"sources": []})
        with patch(
            "module_source.src.service.subscription_tools.fetch_feed",
            new=AsyncMock(side_effect=FeedError("超时")),
        ):
            result = await self.tools.read_subscription_articles(["0"])
        self.assertEqual(result.state, "error")
        self.assertEqual(payload(result)["articles"], [])
        self.assertEqual(payload(result)["warnings"][0]["message"], "超时")
