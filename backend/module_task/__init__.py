"""生成任务的公共接口。"""

from .src.model import GenerationTask, TaskRecord, TaskSource
from .src.service.task_service import create_task, update_task_state

__all__ = ["GenerationTask", "TaskRecord", "TaskSource", "create_task", "update_task_state"]
