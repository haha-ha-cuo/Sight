from dataclasses import dataclass


@dataclass
class FeedArticle:
    id: str
    title: str
    url: str
    source: str
    published_at: str | None
    feed_summary: str
    summary: str
    summary_kind: str = "feed"
    source_url: str | None = None
