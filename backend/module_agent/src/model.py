from datetime import datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import Base, new_id, utcnow


class AgentProfile(Base):
    __tablename__ = "AgentProfile"

    id: Mapped[str] = mapped_column("配置编号", String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column("用户编号", ForeignKey("User.用户编号"), index=True)
    name: Mapped[str] = mapped_column("配置名称", String(60))
    provider: Mapped[str] = mapped_column("模型供应商", String(20))
    model: Mapped[str] = mapped_column("模型名称", String(100))
    system_prompt: Mapped[str] = mapped_column(
        "系统提示词", Text, default="你是中文资讯助手，回答简洁、准确。"
    )
    created_at: Mapped[datetime] = mapped_column("创建时间", default=utcnow)
