import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from agentscope.message import TextBlock, ToolCallBlock, ToolResultBlock
from agentscope.model import ChatResponse

from module_article import Article
from moudles_common import create_model, get_session
from moudles_common.test.workspace_fixture import PASSWORD, WorkspaceTestCase, call


class ConversationFlowTests(WorkspaceTestCase):
    def test_graph_runs_registered_tools_with_owned_sources_and_saves_only_final_pair(self):
        source = call(
            self.client,
            "POST",
            "/api/source",
            {"name": "我的订阅", "url": "https://example.com/mine"},
        ).json["source"]
        other = self.app.test_client()
        call(other, "POST", "/api/user/register", {"username": "bob", "password": PASSWORD})
        call(
            other, "POST", "/api/source", {"name": "别人的订阅", "url": "https://example.com/other"}
        )
        conversation_id = self.new_chat()
        model = create_model(dict(self.app.config))
        observed = []

        async def fetch(url, limit):
            self.assertFalse(get_session().in_transaction())
            self.assertEqual(url, source["url"])
            return "真实来源", [
                Article(
                    id="a1",
                    title="工具返回的文章",
                    url="https://example.com/news",
                    source="真实来源",
                    published_at=None,
                    feed_summary="摘要",
                    source_id=None,
                    source_url=None,
                    collected_at=datetime.now(UTC),
                )
            ]

        async def model_api(model_name, messages, **kwargs):
            self.assertFalse(get_session().in_transaction())
            results = {
                block.name: json.loads(block.output[0].text)
                for msg in messages
                for block in msg.content
                if isinstance(block, ToolResultBlock)
            }
            if "list_subscriptions" not in results:
                block = ToolCallBlock(id="list", name="list_subscriptions", input="{}")
            elif "read_subscription_articles" not in results:
                self.assertEqual(results["list_subscriptions"]["sources"], [source])
                block = ToolCallBlock(
                    id="read",
                    name="read_subscription_articles",
                    input=json.dumps({"source_ids": [source["id"]], "limit": 3}),
                )
            else:
                observed.append(results["read_subscription_articles"])
                block = TextBlock(text="[工具返回的文章](https://example.com/news) — 真实来源")
            return ChatResponse(content=[block], is_last=True)

        with (
            patch("moudles_common.src.service.chat.create_model", return_value=model),
            patch.object(model, "_call_api", side_effect=model_api),
            patch("module_source.src.service.subscription_tools.fetch_feed", side_effect=fetch),
        ):
            result = call(
                self.client,
                "POST",
                "/api/message",
                {"conversation_id": conversation_id, "content": "看看我的订阅有什么新闻"},
            )
        self.assertEqual(result.status_code, 201, result.json)
        self.assertEqual(len(observed), 1)
        self.assertEqual(observed[0]["articles"][0]["url"], "https://example.com/news")
        saved = self.client.get(f"/api/conversation/{conversation_id}").json["messages"]
        self.assertEqual([msg["role"] for msg in saved], ["user", "assistant"])
        self.assertIn("https://example.com/news", saved[1]["content"])
        self.assertEqual(self.client.get("/api/reading").json["readings"], [])

    def test_plain_chat_does_not_fetch_and_tool_state_is_not_replayed(self):
        conversation_id = self.new_chat()
        model = create_model(dict(self.app.config))
        response = ChatResponse(content=[TextBlock(text="你好")], is_last=True)
        with (
            patch("moudles_common.src.service.chat.create_model", return_value=model),
            patch.object(model, "_call_api", new=AsyncMock(return_value=response)) as api,
            patch("module_source.src.service.subscription_tools.fetch_feed") as fetch,
        ):
            for text in ["你好", "继续聊"]:
                result = call(
                    self.client,
                    "POST",
                    "/api/message",
                    {"conversation_id": conversation_id, "content": text},
                )
                self.assertEqual(result.status_code, 201)
            fetch.assert_not_called()
        self.assertEqual(api.await_count, 2)
        self.assertEqual(
            len(self.client.get(f"/api/conversation/{conversation_id}").json["messages"]), 4
        )
