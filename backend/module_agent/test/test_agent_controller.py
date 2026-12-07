from sqlalchemy.orm import Session

from module_conversation import Conversation
from moudles_common.test.workspace_fixture import WorkspaceTestCase, call


class ModuleAgentTests(WorkspaceTestCase):
    def test_agent_crud_and_snapshot(self):
        id = self.new_chat()
        update = {**self.agent, "name": "已更新助手", "system_prompt": "新的提示词"}
        self.assertEqual(
            call(self.client, "PUT", f"/api/agents/{self.agent['id']}", update).status_code, 200
        )
        detail = self.client.get(f"/api/conversations/{id}").json
        self.assertEqual(detail["conversation"]["agent_name"], self.agent["name"])
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertNotEqual(db.get(Conversation, id).system_prompt, "新的提示词")
        self.assertEqual(
            call(self.client, "DELETE", f"/api/agents/{self.agent['id']}").status_code, 204
        )
        detail = self.client.get(f"/api/conversations/{id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIsNone(detail.json["conversation"]["agent_id"])

    def test_agent_validation(self):
        for body in (
            [],
            {},
            {**self.agent, "provider": "unknown"},
            {**self.agent, "system_prompt": " "},
        ):
            self.assertEqual(call(self.client, "POST", "/api/agents", body).status_code, 400)
