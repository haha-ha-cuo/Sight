"""生成任务及配置关联；不隐式执行持久化。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class GenerationTask:
    id: str
    user_id: str
    requirement: str
    rules_snapshot: dict
    agent_snapshot: dict
    sources_snapshot: list[dict]
    status: str
    errors_and_warnings: list
    started_at: datetime | None
    finished_at: datetime | None


@dataclass(frozen=True)
class TaskLinks:
    task_id: str
    agent_id: str
    source_ids: tuple[str, ...]
    message_id: str | None
