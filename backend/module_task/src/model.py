"""单次清单生成的输入快照与运行状态。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class GenerationTask:
    id: str
    user_id: str | None
    requirement: str
    rules_snapshot: dict
    agent_snapshot: dict
    sources_snapshot: list[dict]
    status: str
    errors_and_warnings: list[str]
    started_at: datetime | None
    finished_at: datetime | None
