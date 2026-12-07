import unittest
from types import SimpleNamespace

from .. import build_digest_item


class DigestItemTests(unittest.TestCase):
    def setUp(self):
        self.digest = SimpleNamespace(id="digest")
        self.article = SimpleNamespace(id="article", title="原文标题", url="https://example.com")
        self.entry = {"id": "article", "summary": "生成摘要"}

    def test_snapshot_uses_original_article_and_keeps_missing_score(self):
        self.entry.update(title="模型改写", url="https://untrusted.example.com")
        item = build_digest_item(self.digest, self.article, self.entry, 1)
        self.article.title = "原文修改"
        self.assertEqual(item.title_snapshot, "原文标题")
        self.assertEqual(item.link_snapshot, "https://example.com")
        self.assertEqual(item.summary, "生成摘要")
        self.assertIsNone(item.score)
        self.assertEqual(item.reason, "")

    def test_invalid_reference_score_and_position_are_rejected(self):
        for changes in (
            {"id": "foreign"},
            {"score": float("nan")},
            {"score": True},
            {"score": "high"},
            {"summary": None},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                build_digest_item(self.digest, self.article, {**self.entry, **changes}, 1)
        for position in (0, -1, True):
            with self.subTest(position=position), self.assertRaises(ValueError):
                build_digest_item(self.digest, self.article, self.entry, position)
