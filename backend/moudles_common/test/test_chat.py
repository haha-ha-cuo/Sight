import unittest
from unittest.mock import AsyncMock, patch

from agentscope.message import TextBlock
from agentscope.model import ChatResponse

from ..src.service.chat import reply_to_conversation
from ..src.service.model_factory import create_model

TEST_CONFIG = {
    "TESTING": True,
    "SECRET_KEY": "workspace-test-secret",
    "DATABASE_URL": "sqlite+pysqlite:///:memory:",
    "SIGHT_PROVIDER": "deepseek",
    "SIGHT_MODEL": "deepseek-flash",
    "DEEPSEEK_API_KEY": "fake-test-key",
    "DASHSCOPE_API_KEY": "",
}


class ChatAgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_agentscope_text_reply(self):
        model = create_model(TEST_CONFIG)
        response = ChatResponse(content=[TextBlock(text="你好，我是资讯助手。")], is_last=True)
        with (
            patch("moudles_common.src.service.chat.create_model", return_value=model),
            patch.object(model, "_call_api", new=AsyncMock(return_value=response)),
        ):
            result = await reply_to_conversation(
                TEST_CONFIG,
                {
                    "provider": "deepseek",
                    "model": "deepseek-flash",
                    "system_prompt": "请用中文回答",
                },
                [],
                "你好",
            )
        self.assertEqual(result, "你好，我是资讯助手。")
