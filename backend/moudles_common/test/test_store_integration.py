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

        from module_digest import generate_digest

        async def digest(*args):
            self.assertFalse(get_session().in_transaction())
            return await generate_digest(*args)

        with patch(
            "module_conversation.src.service.conversation_flow.reply_to_conversation",
            side_effect=reply,
        ):
            self.assertEqual(
                call(
                    self.client, "POST", "/api/message", {"conversation_id": id, "content": "问题"}
                ).status_code,
                201,
            )
        with patch(
            "module_digest.src.service.digest_generation_service.generate_digest",
            side_effect=digest,
        ):
            self.assertEqual(
                call(self.client, "POST", "/api/digest", {"demo": True}).status_code, 200
            )

    def test_repeated_init_preserves_data(self):
        init_schema(self.app)
        self.assertEqual(self.client.get("/api/agent").json["agents"][0]["id"], self.agent["id"])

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
                "/api/user/register",
                {"username": "persisted", "password": PASSWORD},
            )
            call(
                client,
                "POST",
                "/api/source",
                {"name": "持久订阅", "url": "https://example.com/feed"},
            )
            call(client, "POST", "/api/digest", {"demo": True})
            first.extensions["sight_engine"].dispose()
            second = create_app(settings)
            try:
                client = second.test_client()
                response = call(
                    client,
                    "POST",
                    "/api/user/login",
                    {"username": "persisted", "password": PASSWORD},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(client.get("/api/source").json["sources"]), 1)
                self.assertEqual(len(client.get("/api/digest").json["digests"]), 1)
            finally:
                second.extensions["sight_engine"].dispose()
