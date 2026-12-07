import unittest
from copy import deepcopy
from datetime import UTC, datetime
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from module_agent import AgentService
from module_conversation import ConversationService
from module_message import Message, MessageService
from module_user import UserService
from moudles_common import Base, ServiceError

from .. import TaskService, update_task_state


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.profile = SimpleNamespace(
            id="agent",
            user_id="u1",
            name="助手",
            provider="deepseek",
            model="model",
            system_prompt="prompt",
            api_key="secret",
        )
        self.source = SimpleNamespace(
            id="source", user_id="u1", name="源", url="https://example.com", enabled=True
        )
        self.service = TaskService(None)

    def create_task(self):
        return self.service.create_task(
            "u1", "需求", {"topics": ["科技"]}, self.profile, [self.source]
        )

    def test_snapshots_are_independent_and_exclude_credentials(self):
        rules = {"topics": ["科技"]}
        task, links = self.service.create_task("u1", "需求", rules, self.profile, [self.source])
        rules["topics"].append("经济")
        self.profile.system_prompt = "new"
        self.source.url = "https://changed.example.com"
        self.assertEqual(task.rules_snapshot["topics"], ["科技"])
        self.assertEqual(task.agent_snapshot["system_prompt"], "prompt")
        self.assertNotIn("api_key", task.agent_snapshot)
        self.assertEqual(task.sources_snapshot[0]["url"], "https://example.com")
        self.assertEqual(links.source_ids, ("source",))
        self.assertEqual(task.status, "pending")

    def test_disabled_or_foreign_sources_are_rejected(self):
        self.source.enabled = False
        with self.assertRaises(ValueError):
            self.create_task()
        self.source.enabled = True
        self.source.user_id = "u2"
        with self.assertRaises(ServiceError):
            self.create_task()

    def test_invalid_transition_preserves_task_and_terminal_state(self):
        task, _ = self.create_task()
        now = datetime.now(UTC)
        before = deepcopy(task)
        with self.assertRaises(ValueError):
            update_task_state(task, "success", [], now)
        self.assertEqual(task, before)
        update_task_state(task, "start", [], now)
        issues = ["源超时"]
        update_task_state(task, "failure", issues, now)
        issues.clear()
        self.assertEqual(task.status, "failed")
        self.assertEqual(task.started_at, now)
        self.assertEqual(task.finished_at, now)
        self.assertEqual(task.errors_and_warnings, ["源超时"])
        with self.assertRaises(ValueError):
            update_task_state(task, "start", [], now)

    def test_trigger_message_must_belong_to_current_user(self):
        engine = create_engine("sqlite+pysqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            owner = UserService(db).register_user("alice", "test-password", "deepseek", "model")
            agent = AgentService(db).list_agents(owner["id"])[0]
            chat = ConversationService(db).create_conversation(owner["id"], agent["id"])
            turn = ConversationService(db).prepare_turn(owner["id"], chat["conversation"]["id"])
            pair = MessageService(db).save_turn(turn, "问题", "回答")
            message = db.get(Message, pair["messages"][0]["id"])
            with self.assertRaises(ServiceError) as caught:
                TaskService(db).create_task("u1", "需求", {}, self.profile, [self.source], message)
            self.assertEqual(caught.exception.code, "not_found")
            self.profile.user_id = self.source.user_id = owner["id"]
            task, links = TaskService(db).create_task(
                owner["id"], "需求", {}, self.profile, [self.source], message
            )
            self.assertEqual(links.message_id, message.id)
            self.assertEqual(task.user_id, owner["id"])
