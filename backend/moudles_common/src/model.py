from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import DeclarativeBase


def new_id() -> str:
    return uuid4().hex


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def iso(value: datetime) -> str:
    return value.replace(tzinfo=UTC).isoformat()


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime().with_variant(DATETIME(fsp=6), "mysql")}


# 地址的路径与查询参数区分大小写。
URL_TYPE = String(2048).with_variant(String(2048, collation="utf8mb4_bin"), "mysql")
