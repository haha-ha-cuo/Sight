"""公开字段白名单；不查询数据库或执行业务操作。"""

from moudles_common import iso

from ..model import Conversation


def conversation_to_vo(row: Conversation) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "agent_id": row.agent_id,
        "agent_name": row.agent_name,
        "provider": row.provider,
        "model": row.model,
        "updated_at": iso(row.updated_at),
    }
