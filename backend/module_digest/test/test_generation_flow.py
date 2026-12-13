"""从 HTTP 生成到领域快照保存，覆盖筛选、授权和失败边界。"""

from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from module_article import ArticleRecord
from module_digest import Digest
from module_digest_item import DigestItem
from module_reading import ReadingRecord
from module_source import parse_feed
from module_task import TaskRecord, TaskSource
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
            digest = db.get(Digest, result["id"])
            task = db.get(TaskRecord, digest.task_id)
            self.assertEqual(task.id, result["task"]["id"])
            self.assertEqual(task.agent_id, self.agent["id"])
            self.assertEqual(task.system_prompt, self.agent["system_prompt"])
            self.assertEqual(db.scalar(select(TaskSource)).source_id, self.source["id"])
            articles = db.scalars(
                select(ArticleRecord).where(ArticleRecord.task_id == task.id)
            ).all()
            self.assertEqual(len(articles), len(self.articles))
            self.assertEqual(db.scalar(select(func.count()).select_from(DigestItem)), 2)
            self.assertTrue(all(a.source_id == self.source["id"] for a in articles))
            self.assertNotIn("DEEPSEEK_API_KEY", str(vars(task)))
            self.assertNotIn(self.app.config["DEEPSEEK_API_KEY"], str(vars(task)))
        call(self.client, "DELETE", f"/api/source/{self.source['id']}")
        call(self.client, "DELETE", f"/api/agent/{self.agent['id']}")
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
            # 每次采集均有独立文章编号，保留候选引用一致性。
            parsed = parse_feed(DEMO, self.source["url"], 20)
            ids = {old.id: new.id for old, new in zip(self.articles, parsed[1], strict=True)}
            for item in data["articles"]:
                item["article_id"] = ids.get(item["article_id"], item["article_id"])
            agent = AsyncMock()
            agent.reply.return_value.structured_output = data
            with (
                self.subTest(data=data),
                patch(f"{GENERATION}.fetch_feed", new=AsyncMock(return_value=parsed)),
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
                        [a.id for a in parsed[1][:2]],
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
            self.assertIsNone(db.scalar(select(TaskSource)).source_id)
            self.assertTrue(all(a.source_id is None for a in db.scalars(select(ArticleRecord))))
        self.assertEqual(other.get(f"/api/digest/{response.json['id']}").status_code, 404)

    def test_save_failure_does_not_return_success_or_leave_partial_record(self):
        commit = Session.commit

        def fail_save(db):
            if any(isinstance(row, DigestItem) for row in db.new):
                db.flush()
                raise SQLAlchemyError("private storage details")
            return commit(db)

        with patch.object(Session, "commit", new=fail_save):
            response = self.request(demo=True, mode="feed", requirement="")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private storage details", str(response.json))
        with Session(self.app.extensions["sight_engine"]) as db:
            for model in (TaskRecord, TaskSource, ArticleRecord, Digest, DigestItem):
                self.assertEqual(db.scalar(select(func.count()).select_from(model)), 0)

    def test_reading_links_only_own_article_and_survives_digest_deletion(self):
        with patch(f"{GENERATION}.fetch_feed", return_value=self.parsed):
            result = self.request(mode="feed", requirement="").json
        article = result["articles"][0]
        body = {**article, "article_id": article["id"]}
        other = self.app.test_client()
        call(other, "POST", "/api/user/register", {"username": "other", "password": PASSWORD})
        self.assertEqual(call(other, "POST", "/api/reading", body).status_code, 404)
        reading = call(self.client, "POST", "/api/reading", body).json["reading"]
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertEqual(db.get(ReadingRecord, reading["id"]).article_id, article["id"])
        self.assertEqual(
            call(self.client, "DELETE", f"/api/digest/{result['id']}").status_code, 204
        )
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertIsNone(db.get(ReadingRecord, reading["id"]).article_id)
            for model in (TaskRecord, TaskSource, ArticleRecord, Digest, DigestItem):
                self.assertIsNone(db.scalar(select(model)))
        self.assertEqual(self.client.get("/api/reading").json["readings"], [reading])

    def test_new_inputs_are_validated(self):
        for fields in [
            {"requirement": None},
            {"requirement": "x" * 1001},
            {"mode": "feed"},
            {"agent_id": ""},
        ]:
            with self.subTest(fields=fields):
                self.assertEqual(self.request(**fields).status_code, 400)
