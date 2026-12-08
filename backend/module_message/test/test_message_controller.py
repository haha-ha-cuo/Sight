from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from module_conversation import Conversation, ConversationService
from module_message import Message
from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleMessageTests(WorkspaceTestCase):
    def test_chat_saves_pair_and_replays_history(self):
        id = self.new_chat()
        mock = AsyncMock(return_value="这是助手的回复。")
        with patch("module_conversation.src.service.conversation_flow.reply_to_conversation", mock):
            first = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "第一问"}
            )
            second = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "第二问"}
            )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(mock.call_args_list[0].args[2], [])
        self.assertEqual(
            [msg["role"] for msg in mock.call_args_list[1].args[2]], ["user", "assistant"]
        )
        self.assertEqual(len(self.client.get(f"/api/conversation/{id}").json["messages"]), 4)
        self.assertEqual(
            self.client.get("/api/conversation").json["conversations"][0]["title"], "第一问"
        )

    def test_chat_failure_does_not_save_partial_turn(self):
        id = self.new_chat()
        with patch(
            "module_conversation.src.service.conversation_flow.reply_to_conversation",
            new=AsyncMock(side_effect=RuntimeError("secret response")),
        ):
            response = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "你好"}
            )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("secret response", response.get_data(as_text=True))
        self.assertEqual(self.client.get(f"/api/conversation/{id}").json["messages"], [])

    def test_chat_requires_provider_key(self):
        self.app.config["DEEPSEEK_API_KEY"] = ""
        id = self.new_chat()
        response = call(
            self.client, "POST", "/api/message", {"conversation_id": id, "content": "你好"}
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.client.get(f"/api/conversation/{id}").json["messages"], [])

    def test_deleted_conversation_rejects_late_reply(self):
        id = self.new_chat()

        async def delete_during_inference(*args):
            with Session(self.app.extensions["sight_engine"]) as db:
                ConversationService(db).remove_conversation(self.user_id, id)
            return "迟到的回复"

        with patch(
            "module_conversation.src.service.conversation_flow.reply_to_conversation",
            side_effect=delete_during_inference,
        ):
            response = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "问题"}
            )
        self.assertEqual(response.status_code, 409)
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Message)), 0)

    def test_message_write_failure_rolls_back_revision(self):
        id = self.new_chat()
        with (
            patch(
                "module_conversation.src.service.conversation_flow.reply_to_conversation",
                new=AsyncMock(return_value="回复"),
            ),
            patch(
                "sqlalchemy.orm.Session.add_all",
                side_effect=SQLAlchemyError("private detail"),
            ),
        ):
            response = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "问题"}
            )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private detail", response.get_data(as_text=True))
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.get(Conversation, id).revision, 0)
            self.assertEqual(db.scalar(select(func.count()).select_from(Message)), 0)

    def test_concurrent_chat_change_is_rejected(self):
        id = self.new_chat()

        async def another_turn(*args):
            with Session(self.app.extensions["sight_engine"]) as db:
                db.get(Conversation, id).revision = 2
                db.add_all(
                    [
                        Message(conversation_id=id, position=1, role="user", content="另一问"),
                        Message(conversation_id=id, position=2, role="assistant", content="另一答"),
                    ]
                )
                db.commit()
            return "迟到的回复"

        with patch(
            "module_conversation.src.service.conversation_flow.reply_to_conversation",
            side_effect=another_turn,
        ):
            response = call(
                self.client, "POST", "/api/message", {"conversation_id": id, "content": "你好"}
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(len(self.client.get(f"/api/conversation/{id}").json["messages"]), 2)
