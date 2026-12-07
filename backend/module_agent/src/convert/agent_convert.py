"""公开字段白名单；不查询数据库或执行业务操作。"""

from ..model import AgentProfile


def agent_to_vo(row: AgentProfile) -> dict:
    return {key: getattr(row, key) for key in ("id", "name", "provider", "model", "system_prompt")}
