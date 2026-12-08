"""用户阅读记录，沿用已有表以保留历史数据。"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import Base, new_id, utcnow


class ReadingRecord(Base):
    """用户打开原文时的标题与来源快照，不代表已抓取文章全文。"""

    __tablename__ = "article_read_records"
    __table_args__ = (UniqueConstraint("user_id", "url_hash"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(2048))
    url_hash: Mapped[str] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(200))
    read_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
