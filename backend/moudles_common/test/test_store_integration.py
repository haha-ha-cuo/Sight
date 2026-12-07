import tempfile
from pathlib import Path
from unittest.mock import patch

from main import create_app
from moudles_common import get_session, init_schema
from moudles_common.test.workspace_fixture import PASSWORD, TEST_CONFIG, WorkspaceTestCase, call


class MoudlesCommonTests(WorkspaceTestCase):
    def test_inference_runs_without_database_transaction(self):
        id = self.new_chat()

        async def reply(*args):
            self.assertFalse(get_session().in_transaction())
            return "回复"

        async def digest(*args):
            self.assertFalse(get_session().in_transaction())
            return {"overview": "摘要", "articles": [], "demo": True}

        with patch(
            "module_message.src.controller.message_controller.reply_to_conversation",
            side_effect=reply,
        ):
            self.assertEqual(
                call(
                    self.client, "POST", f"/api/conversations/{id}/messages", {"content": "问题"}
                ).status_code,
                201,
            )
        with patch(
            "module_digest.src.controller.rss_controller.generate_digest", side_effect=digest
        ):
            self.assertEqual(
                call(self.client, "POST", "/api/digests", {"demo": True}).status_code, 200
            )

    def test_repeated_init_preserves_data(self):
        init_schema(self.app)
        self.assertEqual(self.client.get("/api/agents").json["agents"][0]["id"], self.agent["id"])

    def test_data_survives_new_app_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = {
                **TEST_CONFIG,
                "DATABASE_URL": f"sqlite+pysqlite:///{Path(directory) / 'sight.db'}",
            }
            first = create_app(settings)
            init_schema(first)
            client = first.test_client()
            call(
                client,
                "POST",
                "/api/auth/register",
                {"username": "persisted", "password": PASSWORD},
            )
            call(
                client,
                "POST",
                "/api/sources",
                {"name": "持久订阅", "url": "https://example.com/feed"},
            )
            call(client, "POST", "/api/digests", {"demo": True})
            first.extensions["sight_engine"].dispose()
            second = create_app(settings)
            try:
                client = second.test_client()
                response = call(
                    client,
                    "POST",
                    "/api/auth/login",
                    {"username": "persisted", "password": PASSWORD},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(client.get("/api/sources").json["sources"]), 1)
                self.assertEqual(len(client.get("/api/digests").json["digests"]), 1)
            finally:
                second.extensions["sight_engine"].dispose()
