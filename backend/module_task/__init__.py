"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.model import GenerationTask, TaskLinks
from .src.service.task_service import TaskService, update_task_state

__all__ = ["GenerationTask", "TaskLinks", "TaskService", "update_task_state"]
