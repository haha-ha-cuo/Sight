import unittest

from main import create_app
from moudles_common import init_schema

TEST_CONFIG = {
    "TESTING": True,
    "SECRET_KEY": "workspace-test-secret",
    "DATABASE_URL": "sqlite+pysqlite:///:memory:",
    "SIGHT_PROVIDER": "deepseek",
    "SIGHT_MODEL": "deepseek-flash",
    "DEEPSEEK_API_KEY": "fake-test-key",
    "DASHSCOPE_API_KEY": "",
}
PASSWORD = "test-password-123"


def call(client, method, path, data=None):
    token = client.get("/api/auth/me").json["csrf_token"]
    return client.open(path, method=method, json=data, headers={"X-CSRF-Token": token})


class WorkspaceTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TEST_CONFIG)
        init_schema(self.app)
        self.addCleanup(self.app.extensions["sight_engine"].dispose)
        self.client = self.app.test_client()
        response = call(
            self.client, "POST", "/api/auth/register", {"username": "alice", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 201)
        self.user_id = response.json["user"]["id"]
        self.agent = self.client.get("/api/agents").json["agents"][0]

    def new_chat(self):
        response = call(self.client, "POST", "/api/conversations", {"agent_id": self.agent["id"]})
        self.assertEqual(response.status_code, 201)
        return response.json["conversation"]["id"]
