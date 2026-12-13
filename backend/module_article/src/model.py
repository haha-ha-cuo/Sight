"""采集文章保留原始来源信息，不存放模型生成的摘要。"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import URL_TYPE, Base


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


class ArticleRecord(Base):
    __tablename__ = "Article"

    id: Mapped[str] = mapped_column("文章编号", String(32), primary_key=True)
    task_id: Mapped[str] = mapped_column(
        "任务编号", ForeignKey("GenerationTask.任务编号", ondelete="CASCADE"), index=True
    )
    source_id: Mapped[str | None] = mapped_column(
        "订阅编号", ForeignKey("RssSource.订阅编号", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column("标题", String(500))
    url: Mapped[str] = mapped_column("原文地址", Text)
    source: Mapped[str] = mapped_column("来源名称", Text)
    source_url: Mapped[str | None] = mapped_column("来源地址", URL_TYPE)
    published_at: Mapped[datetime | None] = mapped_column("发布时间")
    feed_summary: Mapped[str] = mapped_column("订阅摘要", Text)
    collected_at: Mapped[datetime] = mapped_column("采集时间")
