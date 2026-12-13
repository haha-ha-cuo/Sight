from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import URL_TYPE, Base, new_id, utcnow


class RssSource(Base):
    __tablename__ = "RssSource"
    __table_args__ = (
        # utf8mb4 的完整长地址会超出 InnoDB 索引长度，使用函数索引。
        Index(
            "uq_source_url", "用户编号", text("(UNHEX(SHA2(`订阅地址`, 256)))"), unique=True
        ).ddl_if(dialect="mysql"),
        Index("uq_source_url", "用户编号", "订阅地址", unique=True).ddl_if(dialect="sqlite"),
    )

    id: Mapped[str] = mapped_column("订阅编号", String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column("用户编号", ForeignKey("User.用户编号"))
    name: Mapped[str] = mapped_column("订阅名称", String(80))
    url: Mapped[str] = mapped_column("订阅地址", URL_TYPE)
    created_at: Mapped[datetime] = mapped_column("创建时间", default=utcnow)
