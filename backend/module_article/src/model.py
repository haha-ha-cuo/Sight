"""采集文章的目标领域对象。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Article:
    id: str
    source_id: str
    title: str
    url: str
    published_at: datetime | None
    feed_summary: str
    collected_at: datetime
