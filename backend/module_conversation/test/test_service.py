import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from module_agent import AgentService
from module_conversation import Conversation, ConversationService
from module_message import Message
from module_user import UserService
from moudles_common import Base, ServiceError


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            user = UserService(db).register_user(
                "alice", "test-password-123", "deepseek", "deepseek-flash"
            )
            self.user_id = user["id"]
            self.agent = AgentService(db).list_agents(self.user_id)[0]

    def new_chat(self):
        with Session(self.engine) as db:
            return ConversationService(db).create_conversation(self.user_id, self.agent["id"])[
                "conversation"
            ]["id"]

    def test_service_works_without_request_context_and_enforces_ownership(self):
        with Session(self.engine) as db:
            profile = AgentService(db).get_agent(self.user_id, self.agent["id"])
            self.assertIsInstance(profile, dict)
            self.assertNotIn("password_hash", UserService(db).get_user(self.user_id))
            with self.assertRaises(ServiceError) as caught:
                AgentService(db).get_agent("another-user", self.agent["id"])
            self.assertEqual(caught.exception.code, "not_found")

    def test_prepared_turn_bounds_history_and_uses_snapshot(self):
        id = self.new_chat()
        with Session(self.engine) as db:
            row = db.get(Conversation, id)
            row.revision = 24
            for position in range(1, 25):
                db.add(
                    Message(
                        conversation_id=id,
                        position=position,
                        role="user" if position % 2 else "assistant",
                        content=str(position) + "x" * 2998,
                    )
                )
            db.commit()
            service = ConversationService(db)
            turn = service.prepare_turn(self.user_id, id)
            self.assertFalse(db.in_transaction())
            self.assertLessEqual(len(turn.history), 20)
            self.assertLessEqual(sum(len(msg["content"]) for msg in turn.history), 24000)
            self.assertEqual(turn.history[0]["role"], "user")
            self.assertTrue(turn.history[-1]["content"].startswith("24"))
            self.assertEqual(turn.profile["model"], self.agent["model"])
