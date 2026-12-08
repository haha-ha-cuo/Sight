import unittest
from unittest.mock import AsyncMock, patch

from main import create_app
from module_source import FeedError


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(
            TESTING=True,
            SIGHT_PROVIDER="deepseek",
            SIGHT_MODEL="deepseek-flash",
            DEEPSEEK_API_KEY="",
            DASHSCOPE_API_KEY="",
        )
        self.client = self.app.test_client()
        db = patch(
            "moudles_common.src.controller.health_controller.get_connection",
            side_effect=AssertionError("RSS 原型不得访问数据库"),
        )
        db.start()
        self.addCleanup(db.stop)

    def test_demo_and_health_without_database(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        response = self.client.post("/api/digest", json={"demo": True, "limit": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json["articles"]), 2)
        self.assertTrue(response.json["demo"])

    def test_config_never_exposes_keys(self):
        self.app.config["DEEPSEEK_API_KEY"] = "private-test-key"
        response = self.client.get("/api/digest/config")
        self.assertTrue(response.json["ai_available"])
        self.assertNotIn("private-test-key", response.get_data(as_text=True))
        self.app.config["SIGHT_PROVIDER"] = "dashscope"
        self.assertFalse(self.client.get("/api/digest/config").json["ai_available"])

    def test_invalid_request_shapes(self):
        for payload in [
            [],
            {},
            {"demo": "true"},
            {"demo": True, "mode": []},
            {"demo": True, "limit": True},
            {"demo": True, "limit": 21},
            {"urls": "https://example.com"},
            {"urls": [1]},
            {"urls": ["file:///test"]},
            {"urls": ["https://example.com"] * 6},
        ]:
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/api/digest", json=payload).status_code, 400)

    def test_malformed_json(self):
        response = self.client.post("/api/digest", data="{", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post("/api/digest", data="abc").status_code, 400)

    def test_ai_requires_selected_provider_key(self):
        self.app.config["DASHSCOPE_API_KEY"] = "unrelated-provider-key"
        response = self.client.post("/api/digest", json={"demo": True, "mode": "ai"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("DEEPSEEK_API_KEY", response.json["message"])

    def test_feed_failure_is_502(self):
        with patch(
            "module_digest.src.service.generation_service.fetch_feed",
            new=AsyncMock(side_effect=FeedError("失败")),
        ):
            response = self.client.post("/api/digest", json={"urls": ["https://example.com/"]})
        self.assertEqual(response.status_code, 502)
