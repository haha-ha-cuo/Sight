"""文章公开输出始终使用采集信息。"""

from moudles_common import iso

from ..model import Article, ArticleRecord


def article_to_vo(article: Article | ArticleRecord) -> dict:
    return {
        "id": article.id,
        "title": article.title,
        "url": article.url,
        "source": article.source,
        "source_url": article.source_url,
        "published_at": iso(article.published_at) if article.published_at else None,
        "feed_summary": article.feed_summary,
        "summary": article.feed_summary or "该订阅条目未提供摘要，请查看原文。",
        "summary_kind": "feed",
    }
