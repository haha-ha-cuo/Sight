import unittest
from copy import deepcopy
from datetime import UTC, datetime

from .. import create_task, update_task_state


class TaskTests(unittest.TestCase):
    def test_snapshots_are_independent_and_exclude_credentials(self):
        rules = {"topics": ["科技"]}
        profile = {
            "id": "agent",
            "provider": "deepseek",
            "model": "model",
            "system_prompt": "prompt",
            "api_key": "secret",
        }
        source = {"id": "source", "url": "https://example.com", "name": "源"}
        task = create_task("u1", "需求", rules, profile, [source])
        rules["topics"].append("经济")
        profile["system_prompt"] = "new"
        source["url"] = "https://changed.example.com"
        self.assertEqual(task.rules_snapshot["topics"], ["科技"])
        self.assertEqual(task.agent_snapshot["system_prompt"], "prompt")
        self.assertNotIn("api_key", task.agent_snapshot)
        self.assertEqual(task.sources_snapshot[0]["url"], "https://example.com")
        self.assertEqual(task.status, "pending")

    def test_guest_and_unsaved_sources_have_no_fabricated_owner_or_foreign_key(self):
        task = create_task(None, "", {}, {}, [{"url": "https://example.com"}])
        self.assertIsNone(task.user_id)
        self.assertIsNone(task.agent_snapshot["id"])
        self.assertIsNone(task.sources_snapshot[0]["id"])

    def test_invalid_transition_preserves_task_and_terminal_state(self):
        task = create_task("u1", "", {}, {}, [])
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
