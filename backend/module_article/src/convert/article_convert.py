from ..dto import FeedArticle


def feed_article_to_vo(article: FeedArticle) -> dict:
    """仅输出采集接口的公开字段。"""
    return {
        key: getattr(article, key)
        for key in (
            "id",
            "title",
            "url",
            "source",
            "source_url",
            "published_at",
            "feed_summary",
            "summary",
            "summary_kind",
        )
    }
