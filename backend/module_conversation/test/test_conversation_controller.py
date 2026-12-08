from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from module_message import Message
from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleConversationTests(WorkspaceTestCase):
    def test_conversation_delete_cascades_messages(self):
        id = self.new_chat()
        with patch(
            "module_conversation.src.service.conversation_flow.reply_to_conversation",
            new=AsyncMock(return_value="你好"),
        ):
            call(self.client, "POST", "/api/message", {"conversation_id": id, "content": "你好"})
        self.assertEqual(call(self.client, "DELETE", f"/api/conversation/{id}").status_code, 204)
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Message)), 0)
