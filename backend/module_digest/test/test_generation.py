import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agentscope.message import ToolCallBlock, ToolResultBlock
from agentscope.model import ChatResponse, DeepSeekChatModel

from module_digest import generate_digest
from module_digest.src.convert.digest_convert import generation_to_vo
from module_digest.src.service.agent_factory import create_rss_agent
from module_source.src.service.feed_service import (
    FeedError,
    parse_feed,
)
from module_task import create_task

DEMO = Path(__file__).parents[2].joinpath("module_digest/demo.xml").read_bytes()
CONFIG = {
    "SIGHT_PROVIDER": "deepseek",
    "SIGHT_MODEL": "deepseek-flash",
    "DEEPSEEK_API_KEY": "test-not-a-real-key",
    "DASHSCOPE_API_KEY": "",
}
ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Atom</title>
<entry><title>Article</title><id>urn:1</id><link href="https://example.com/one#top"/>
<updated>2026-11-12T00:00:00Z</updated>
<summary type="html">&lt;p&gt;Hello &amp;amp; world&lt;/p&gt;</summary></entry>
<entry><title>Duplicate</title><link href="https://example.com/one"/></entry>
<entry><title>Unsafe</title><link href="javascript:alert(1)"/></entry></feed>"""


class GenerationTests(unittest.IsolatedAsyncioTestCase):
    async def generate(self, urls, limit, mode, demo, config):
        task = create_task(
            None,
            "",
            {"limit": limit, "mode": mode, "demo": demo},
            {},
            [{"url": url} for url in (["demo"] if demo else urls)],
        )
        self.last_task = task
        result = await generate_digest(task, config)
        self.last_generation = result
        return generation_to_vo(result)

    async def test_partial_failure_and_cross_source_deduplication(self):
        parsed = parse_feed(DEMO, "https://example.com/", 3)
        with patch(
            "module_digest.src.service.generation_service.fetch_feed",
            new=AsyncMock(side_effect=[parsed, parsed, FeedError("超时")]),
        ):
            result = await self.generate(
                ["https://a.com/", "https://b.com/", "https://c.com/"], 20, "feed", False, CONFIG
            )
        self.assertEqual(len(result["articles"]), 3)
        self.assertEqual(
            {article["source_url"] for article in result["articles"]}, {"https://a.com/"}
        )
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["sources"][2]["status"], "error")

    async def test_all_sources_failed(self):
        with patch(
            "module_digest.src.service.generation_service.fetch_feed",
            new=AsyncMock(side_effect=FeedError("超时")),
        ):
            with self.assertRaises(FeedError):
                await self.generate(["https://example.com/"], 10, "feed", False, CONFIG)
        self.assertEqual(self.last_task.status, "failed")
        self.assertIsNotNone(self.last_task.finished_at)

    async def test_empty_feed_skips_model(self):
        with (
            patch(
                "module_digest.src.service.generation_service.fetch_feed",
                new=AsyncMock(return_value=("Empty", [])),
            ),
            patch("module_digest.src.service.generation_service.create_rss_agent") as factory,
        ):
            result = await self.generate(["https://example.com/"], 10, "ai", False, CONFIG)
        self.assertEqual(result["articles"], [])
        factory.assert_not_called()

    async def test_model_failure_keeps_feed_summaries(self):
        with patch(
            "module_digest.src.service.generation_service.create_rss_agent",
            side_effect=RuntimeError("provider failed"),
        ):
            result = await self.generate([], 1, "ai", True, CONFIG)
        self.assertEqual(result["mode"], "feed")
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["articles"][0]["summary_kind"], "feed")

    async def test_invalid_model_article_ids_fall_back(self):
        agent = AsyncMock()
        agent.reply.return_value.structured_output = {
            "overview": "overview",
            "articles": [{"article_id": "invented", "summary": "summary"}],
        }
        with patch(
            "module_digest.src.service.generation_service.create_rss_agent", return_value=agent
        ):
            result = await self.generate([], 1, "ai", True, CONFIG)
        self.assertEqual(result["mode"], "feed")
        self.assertTrue(result["warnings"])

    async def test_real_agentscope_2_tool_and_structured_output_loop(self):
        _, articles = parse_feed(DEMO, "https://example.com/", 1)
        agent = create_rss_agent(CONFIG, articles)
        self.assertIsInstance(agent.model, DeepSeekChatModel)
        self.assertEqual(agent.model.credential.base_url, "https://api.deepseek.com")
        received_data = []

        async def fake_api(model_name, messages, **kwargs):
            # 只替换外部模型响应，真正运行 Agent、权限、工具和结构化输出。
            tool_results = [
                block
                for msg in messages
                for block in msg.content
                if isinstance(block, ToolResultBlock) and block.name == "read_rss_articles"
            ]
            if not tool_results:
                block = ToolCallBlock(id="read-1", name="read_rss_articles", input="{}")
            else:
                received_data.extend(tool_results)
                self.assertEqual(
                    json.loads(tool_results[0].output[0].text)[0]["id"], articles[0].id
                )
                block = ToolCallBlock(
                    id="summary-1",
                    name="GenerateStructuredOutput",
                    input=json.dumps(
                        {
                            "overview": "本次关注 RSS 原型。",
                            "articles": [
                                {
                                    "article_id": articles[0].id,
                                    "summary": "通过 RSS 验证采集与展示链路。",
                                    "reason": "符合阅读需求",
                                }
                            ],
                        }
                    ),
                )
            return ChatResponse(content=[block], is_last=True)

        with (
            patch.object(agent.model, "_call_api", side_effect=fake_api),
            patch(
                "module_digest.src.service.generation_service.parse_feed",
                return_value=("示例", articles),
            ),
            patch(
                "module_digest.src.service.generation_service.create_rss_agent", return_value=agent
            ),
        ):
            result = await self.generate([], 1, "ai", True, CONFIG)
        self.assertTrue(received_data)
        self.assertEqual(result["mode"], "ai")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["articles"][0]["summary"], "通过 RSS 验证采集与展示链路。")
