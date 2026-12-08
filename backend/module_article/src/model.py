"""采集文章保留原始来源信息，不存放模型生成的摘要。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Article:
    id: str
    source_id: str | None
    title: str
    url: str
    published_at: datetime | None
    feed_summary: str
    collected_at: datetime
    source: str
    source_url: str | None
