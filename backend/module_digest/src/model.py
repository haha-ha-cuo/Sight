from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, MappedAsDataclass, mapped_column

from moudles_common import Base


class Digest(MappedAsDataclass, Base):
    __tablename__ = "Digest"
    __table_args__ = (
        Index("ix_digest_recent", "用户编号", "生成时间"),
        CheckConstraint("实际模式 IN ('feed', 'ai')"),
    )

    id: Mapped[str] = mapped_column("清单编号", String(32), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        "用户编号", ForeignKey("User.用户编号"), nullable=False
    )
    task_id: Mapped[str] = mapped_column(
        "任务编号", ForeignKey("GenerationTask.任务编号", ondelete="CASCADE"), unique=True
    )
    title: Mapped[str] = mapped_column("清单标题", String(80))
    overview: Mapped[str] = mapped_column("清单概览", Text)
    mode: Mapped[str] = mapped_column("实际模式", String(8))
    demo: Mapped[bool] = mapped_column("示例标记")
    generated_at: Mapped[datetime] = mapped_column("生成时间")
