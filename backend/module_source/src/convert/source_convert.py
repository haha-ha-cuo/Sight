"""公开字段白名单；不查询数据库或执行业务操作。"""

from ..model import RssSource


def source_to_vo(row: RssSource) -> dict:
    return {"id": row.id, "name": row.name, "url": row.url}
