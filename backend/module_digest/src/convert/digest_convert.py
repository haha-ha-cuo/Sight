"""公开字段白名单；不查询数据库或执行业务操作。"""

from moudles_common import iso

from ..model import DigestRecord


def digest_to_vo(row: DigestRecord) -> dict:
    return {
        "id": row.id,
        "overview": row.overview,
        "created_at": iso(row.created_at),
        "count": len(row.payload.get("articles", [])),
        "demo": row.payload.get("demo", False),
    }
