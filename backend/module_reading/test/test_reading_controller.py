from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from module_reading import ReadingRecord
from moudles_common.test.workspace_fixture import PASSWORD, WorkspaceTestCase, call


class ReadingTests(WorkspaceTestCase):
    def test_opening_same_article_updates_one_record_and_isolates_users(self):
        body = {"title": "文章标题", "url": "https://example.com/article#part", "source": "来源"}
        first = call(self.client, "POST", "/api/reading", body)
        self.assertEqual(first.status_code, 200)
        article = first.json["reading"]
        self.assertEqual(article["url"], "https://example.com/article")
        with Session(self.app.extensions["sight_engine"]) as db:
            db.get(ReadingRecord, article["id"]).read_at = datetime(2025, 1, 1)
            db.commit()
        second = call(self.client, "POST", "/api/reading", {**body, "title": "新标题"})
        self.assertEqual(second.json["reading"]["id"], article["id"])
        self.assertNotEqual(second.json["reading"]["read_at"], "2025-01-01T00:00:00+00:00")
        self.assertEqual(self.client.get("/api/reading").json["readings"], [second.json["reading"]])
        bob = self.app.test_client()
        call(bob, "POST", "/api/user/register", {"username": "bob", "password": PASSWORD})
        self.assertEqual(bob.get("/api/reading").json["readings"], [])
        self.assertEqual(call(bob, "DELETE", f"/api/reading/{article['id']}").status_code, 404)
        bob_record = call(bob, "POST", "/api/reading", body).json["reading"]
        self.assertNotEqual(bob_record["id"], article["id"])
        self.assertEqual(
            call(self.client, "DELETE", f"/api/reading/{article['id']}").status_code, 204
        )
        self.assertEqual(self.client.get("/api/reading").json["readings"], [])
        self.assertEqual(len(bob.get("/api/reading").json["readings"]), 1)

    def test_recording_requires_login_csrf_and_valid_article(self):
        self.assertEqual(self.client.get("/api/article").status_code, 404)
        guest = self.app.test_client()
        self.assertEqual(guest.get("/api/reading").status_code, 401)
        body = {"title": "文章标题", "url": "https://example.com/article", "source": "来源"}
        self.assertEqual(call(guest, "POST", "/api/reading", body).status_code, 401)
        self.assertEqual(self.client.post("/api/reading", json=body).status_code, 403)
        for change in ({"url": "javascript:alert(1)"}, {"title": ""}, {"source": None}):
            with self.subTest(change=change):
                self.assertEqual(
                    call(self.client, "POST", "/api/reading", {**body, **change}).status_code, 400
                )
        with Session(self.app.extensions["sight_engine"]) as db:
            self.assertIsNone(db.scalar(select(ReadingRecord)))
