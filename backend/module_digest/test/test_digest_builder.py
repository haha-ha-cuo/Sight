import unittest
from datetime import UTC, datetime
from types import SimpleNamespace

from module_article import build_article

from .. import build_digest_objects


class DigestBuilderTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(UTC)
        self.task = SimpleNamespace(id="task", user_id="user", status="running")
        self.articles = [
            build_article(
                "source", {"title": f"标题{i}", "url": f"https://example.com/{i}"}, self.now
            )
            for i in range(2)
        ]
        self.result = {
            "overview": "概览",
            "articles": [{"id": a.id, "summary": "摘要"} for a in reversed(self.articles)],
        }

    def test_digest_preserves_selected_order_and_article_links(self):
        digest, items, links = build_digest_objects(
            self.task, self.articles, self.result, "清单", self.now
        )
        self.assertEqual(digest.task_id, self.task.id)
        self.assertEqual([i.article_id for i in items], [a.id for a in reversed(self.articles)])
        self.assertEqual([i.position for i in items], [1, 2])
        self.assertTrue(all(i.digest_id == digest.id for i in items))
        self.assertEqual(links, [(self.task.id, a.id) for a in self.articles])

    def test_duplicate_unknown_articles_and_inactive_task_rejected(self):
        selected = self.result["articles"][0]
        for entries in ([selected, selected], [{"id": "foreign", "summary": "摘要"}]):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                build_digest_objects(
                    self.task,
                    self.articles,
                    {"overview": "", "articles": entries},
                    "清单",
                    self.now,
                )
        self.task.status = "pending"
        with self.assertRaises(ValueError):
            build_digest_objects(self.task, self.articles, self.result, "清单", self.now)
