import unittest
from datetime import UTC, datetime

from .. import build_article


class ArticleTests(unittest.TestCase):
    def test_normalized_fields_create_independent_article(self):
        fields = {"title": " 标题 ", "url": "https://example.com/a", "summary": "原始摘要"}
        now = datetime.now(UTC)
        article = build_article("source-1", fields, now)
        fields["summary"] = "修改后的摘要"
        self.assertEqual(article.title, "标题")
        self.assertEqual(article.source_id, "source-1")
        self.assertEqual(article.feed_summary, "原始摘要")
        self.assertIsNone(article.published_at)
        self.assertEqual(article.collected_at, now)

    def test_invalid_fields_do_not_create_article(self):
        now = datetime.now(UTC)
        for fields in (
            {"url": "https://example.com"},
            {"title": "t", "url": 42},
            {"title": "t", "url": "https://example.com", "summary": []},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                build_article("source", fields, now)
