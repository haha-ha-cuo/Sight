"""公开字段白名单；不查询数据库或执行业务操作。"""

from ..model import User


def user_to_vo(row: User) -> dict:
    return {"id": row.id, "username": row.username}
