from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import Base, new_id, utcnow


class Conversation(Base):
    __tablename__ = "Conversation"
    __table_args__ = (Index("ix_conversation_recent", "用户编号", "更新时间"),)

    id: Mapped[str] = mapped_column("会话编号", String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column("用户编号", ForeignKey("User.用户编号"))
    agent_id: Mapped[str | None] = mapped_column(
        "配置编号", ForeignKey("AgentProfile.配置编号", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column("会话标题", String(80), default="新对话")
    # 配置快照让既有对话不受 Agent 后续编辑或删除的影响。
    agent_name: Mapped[str] = mapped_column("配置名称快照", String(60))
    provider: Mapped[str] = mapped_column("供应商快照", String(20))
    model: Mapped[str] = mapped_column("模型快照", String(100))
    system_prompt: Mapped[str] = mapped_column("系统提示词快照", Text)
    revision: Mapped[int] = mapped_column("并发版本", default=0)
    created_at: Mapped[datetime] = mapped_column("创建时间", default=utcnow)
    updated_at: Mapped[datetime] = mapped_column("更新时间", default=utcnow)
