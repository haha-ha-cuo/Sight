"""从 HTTP 生成到领域快照保存，覆盖筛选、授权和失败边界。"""

from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from module_digest import DigestRecord
from module_source import parse_feed
from moudles_common import get_session
from moudles_common.test.workspace_fixture import PASSWORD, WorkspaceTestCase, call

GENERATION = "module_digest.src.service.generation_service"
DEMO = Path(__file__).parents[2].joinpath("module_digest/demo.xml").read_bytes()


class GenerationFlowTests(WorkspaceTestCase):
    def setUp(self):
        super().setUp()
        self.source = call(
            self.client,
            "POST",
            "/api/source",
            {
                "name": "本人订阅",
                "url": "https://example.com/feed",
            },
        ).json["source"]
        self.parsed = parse_feed(DEMO, self.source["url"], 20)
        self.articles = self.parsed[1]

    def request(self, **fields):
        return call(
            self.client,
            "POST",
            "/api/digest",
            {
                "urls": [self.source["url"]],
                "agent_id": self.agent["id"],
                "mode": "ai",
                "limit": 2,
                "requirement": "开源工具",
                **fields,
            },
        )

    def selected(self, indexes):
        return {
            "overview": "按需求筛选",
            "articles": [
                {
                    "article_id": self.articles[i].id,
                    "summary": f"摘要 {i}",
                    "reason": f"相关理由 {i}",
                    "score": 90 - i,
                }
                for i in indexes
            ],
        }

    def test_selects_and_orders_without_changing_articles_and_saves_complete_aggregate(self):
        original = deepcopy(self.articles)
        agent = AsyncMock()
        agent.reply.return_value.structured_output = self.selected([2, 0])

        async def fetch(url, limit):
            self.assertFalse(get_session().in_transaction())
            self.assertEqual(limit, 20)
            return self.parsed

        with (
            patch(f"{GENERATION}.fetch_feed", side_effect=fetch),
            patch(f"{GENERATION}.create_rss_agent", return_value=agent),
        ):
            response = self.request()
        self.assertEqual(response.status_code, 200, response.json)
        result = response.json
        self.assertEqual(
            [a["id"] for a in result["articles"]], [self.articles[2].id, self.articles[0].id]
        )
        self.assertEqual([a["position"] for a in result["articles"]], [1, 2])
        self.assertEqual(self.articles, original)
        self.assertEqual(result["task"]["status"], "succeeded")
        self.assertTrue(result["task"]["started_at"])
        self.assertTrue(result["task"]["finished_at"])
        self.assertIn("开源工具", agent.reply.call_args.args[0].content[0].text)
        self.assertNotIn("generation", result)
        with Session(self.app.extensions["sight_engine"]) as db:
            stored = db.get(DigestRecord, result["id"]).payload["generation"]
            self.assertEqual(stored["digest"]["id"], result["id"])
            self.assertEqual(len(stored["articles"]), len(self.articles))
            self.assertEqual(len(stored["items"]), 2)
            self.assertTrue(all(a["source_id"] == self.source["id"] for a in stored["articles"]))
            self.assertEqual(stored["task"]["agent_snapshot"]["id"], self.agent["id"])
            self.assertNotIn("DEEPSEEK_API_KEY", str(stored))
            self.assertNotIn(self.app.config["DEEPSEEK_API_KEY"], str(stored))
        self.assertEqual(self.client.get(f"/api/digest/{result['id']}").json, result)

    def test_empty_selection_is_success_and_invalid_selection_falls_back_as_a_whole(self):
        invalid = [
            self.selected([0, 0]),
            self.selected([0, 1, 2]),
            {
                "overview": "无效",
                "articles": [{"article_id": "unknown", "summary": "摘要", "reason": "理由"}],
            },
        ]
        for field, value in [
            ("score", float("nan")),
            ("score", True),
            ("score", 101),
            ("reason", " "),
            ("summary", " "),
        ]:
            data = self.selected([0])
            data["articles"][0][field] = value
            invalid.append(data)
        for data in [self.selected([]), *invalid]:
            agent = AsyncMock()
            agent.reply.return_value.structured_output = data
            with (
                self.subTest(data=data),
                patch(f"{GENERATION}.fetch_feed", new=AsyncMock(return_value=self.parsed)),
                patch(f"{GENERATION}.create_rss_agent", return_value=agent),
            ):
                response = self.request()
                self.assertEqual(response.status_code, 200, response.json)
                if not data["articles"]:
                    self.assertEqual(response.json["mode"], "ai")
                    self.assertEqual(response.json["articles"], [])
                else:
                    self.assertEqual(response.json["mode"], "feed")
                    self.assertTrue(response.json["warnings"])
                    self.assertEqual(
                        [a["id"] for a in response.json["articles"]],
                        [a.id for a in self.articles[:2]],
                    )
                    self.assertTrue(all(a["reason"] == "" for a in response.json["articles"]))

    def test_authorization_and_unsaved_source_snapshots(self):
        other = self.app.test_client()
        call(other, "POST", "/api/user/register", {"username": "other", "password": PASSWORD})
        foreign_agent = other.get("/api/agent").json["agents"][0]
        call(other, "POST", "/api/source", {"name": "别人的源", "url": "https://foreign.com/feed"})
        with patch(f"{GENERATION}.fetch_feed", new=AsyncMock(return_value=self.parsed)) as fetch:
            self.assertEqual(self.request(agent_id=foreign_agent["id"]).status_code, 404)
            fetch.assert_not_called()
            response = self.request(urls=["https://foreign.com/feed"], mode="feed", requirement="")
        self.assertEqual(response.status_code, 200)
        with Session(self.app.extensions["sight_engine"]) as db:
            stored = db.get(DigestRecord, response.json["id"]).payload["generation"]
            self.assertIsNone(stored["task"]["sources_snapshot"][0]["id"])
            self.assertTrue(all(a["source_id"] is None for a in stored["articles"]))
        self.assertEqual(other.get(f"/api/digest/{response.json['id']}").status_code, 404)

    def test_save_failure_does_not_return_success_or_leave_partial_record(self):
        commit = Session.commit

        def fail_save(db):
            if any(isinstance(row, DigestRecord) for row in db.new):
                raise SQLAlchemyError("private storage details")
            return commit(db)

        with patch.object(Session, "commit", new=fail_save):
            response = self.request(demo=True, mode="feed", requirement="")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private storage details", str(response.json))
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(DigestRecord)), 0)

    def test_legacy_payload_remains_readable_and_new_inputs_are_validated(self):
        old = {"overview": "旧清单", "articles": [], "warnings": [], "mode": "feed", "demo": False}
        with Session(self.app.extensions["sight_engine"]) as db:
            row = DigestRecord(user_id=self.user_id, overview=old["overview"], payload=old)
            db.add(row)
            db.commit()
            record_id = row.id
        self.assertEqual(self.client.get(f"/api/digest/{record_id}").json, {**old, "id": record_id})
        for fields in [
            {"requirement": None},
            {"requirement": "x" * 1001},
            {"mode": "feed"},
            {"agent_id": ""},
        ]:
            with self.subTest(fields=fields):
                self.assertEqual(self.request(**fields).status_code, 400)
