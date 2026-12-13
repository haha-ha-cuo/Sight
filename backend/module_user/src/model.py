from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import Base, new_id, utcnow


class User(Base):
    __tablename__ = "User"

    id: Mapped[str] = mapped_column("用户编号", String(32), primary_key=True, default=new_id)
    username: Mapped[str] = mapped_column("用户名", String(32), unique=True)
    password_hash: Mapped[str] = mapped_column("密码哈希", String(255))
    created_at: Mapped[datetime] = mapped_column("注册时间", default=utcnow)
