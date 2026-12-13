"""清单条目保存生成时的内容快照。"""

from sqlalchemy import CheckConstraint, Double, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, MappedAsDataclass, mapped_column

from moudles_common import Base


class DigestItem(MappedAsDataclass, Base):
    __tablename__ = "DigestItem"
    __table_args__ = (
        UniqueConstraint("清单编号", "展示位置"),
        UniqueConstraint("清单编号", "文章编号"),
        CheckConstraint("展示位置 BETWEEN 1 AND 20"),
        CheckConstraint("相关性评分 BETWEEN 0 AND 100"),
        CheckConstraint("摘要类型 IN ('feed', 'ai')"),
    )

    id: Mapped[str] = mapped_column("条目编号", String(32), primary_key=True)
    digest_id: Mapped[str] = mapped_column(
        "清单编号", ForeignKey("Digest.清单编号", ondelete="CASCADE")
    )
    article_id: Mapped[str] = mapped_column(
        "文章编号", ForeignKey("Article.文章编号", ondelete="CASCADE")
    )
    title_snapshot: Mapped[str] = mapped_column("标题快照", String(500))
    link_snapshot: Mapped[str] = mapped_column("链接快照", Text)
    summary: Mapped[str] = mapped_column("摘要", Text)
    summary_kind: Mapped[str] = mapped_column("摘要类型", String(8))
    reason: Mapped[str] = mapped_column("入选理由", Text)
    score: Mapped[float | None] = mapped_column("相关性评分", Double)
    position: Mapped[int] = mapped_column("展示位置")
