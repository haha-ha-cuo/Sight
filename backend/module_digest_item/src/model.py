"""清单条目保存生成时的内容快照。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DigestItem:
    id: str
    digest_id: str
    article_id: str
    title_snapshot: str
    link_snapshot: str
    summary: str
    reason: str
    score: float | None
    position: int
    summary_kind: str = "feed"
