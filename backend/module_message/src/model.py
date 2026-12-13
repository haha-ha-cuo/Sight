from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import Base, new_id, utcnow


class Message(Base):
    __tablename__ = "Message"
    __table_args__ = (
        UniqueConstraint("会话编号", "会话内序号"),
        CheckConstraint("会话内序号 > 0"),
        CheckConstraint("角色 IN ('user', 'assistant')"),
    )

    id: Mapped[str] = mapped_column("消息编号", String(32), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(
        "会话编号", ForeignKey("Conversation.会话编号", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column("会话内序号")
    role: Mapped[str] = mapped_column("角色", String(12))
    content: Mapped[str] = mapped_column("消息内容", Text)
    created_at: Mapped[datetime] = mapped_column("发送时间", default=utcnow)
