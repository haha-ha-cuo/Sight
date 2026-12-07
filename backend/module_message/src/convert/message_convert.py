"""公开字段白名单；不查询数据库或执行业务操作。"""

from moudles_common import iso

from ..model import Message


def message_to_vo(row: Message) -> dict:
    return {
        "id": row.id,
        "role": row.role,
        "content": row.content,
        "created_at": iso(row.created_at),
    }
