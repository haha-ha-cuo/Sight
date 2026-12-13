"""用户阅读记录与最近打开的文章快照。"""

from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import URL_TYPE, Base, new_id, utcnow


class ReadingRecord(Base):
    """用户打开原文时的标题与来源快照，不代表已抓取文章全文。"""

    __tablename__ = "ReadingRecord"
    __table_args__ = (
        Index("ix_reading_recent", "用户编号", "最近打开时间"),
        Index(
            "uq_reading_url", "用户编号", text("(UNHEX(SHA2(`原文地址`, 256)))"), unique=True
        ).ddl_if(dialect="mysql"),
        Index("uq_reading_url", "用户编号", "原文地址", unique=True).ddl_if(dialect="sqlite"),
    )

    id: Mapped[str] = mapped_column("记录编号", String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column("用户编号", ForeignKey("User.用户编号"))
    article_id: Mapped[str | None] = mapped_column(
        "文章编号", ForeignKey("Article.文章编号", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column("标题快照", String(500))
    url: Mapped[str] = mapped_column("原文地址", URL_TYPE)
    source: Mapped[str] = mapped_column("来源名称", String(200))
    read_at: Mapped[datetime] = mapped_column("最近打开时间", default=utcnow)
