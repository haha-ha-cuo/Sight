"""T01、T02：固化任务输入并控制运行状态。"""

from copy import deepcopy
from datetime import datetime

from module_conversation import Conversation
from moudles_common import BaseService, ServiceError, new_id

from ..model import GenerationTask, TaskLinks


class TaskService(BaseService):
    def create_task(self, user_id, requirement, rules, profile, sources, message=None):
        """返回未保存的任务和关联；只复制配置白名单，不复制凭证明文。"""
        if profile.user_id != user_id:
            raise ServiceError("not_found", "智能体配置不存在")
        # 当前订阅模型没有启停接口；未设置 enabled 的已有订阅视为启用。
        active = [source for source in sources if getattr(source, "enabled", True)]
        if not active:
            raise ValueError("至少选择一个已启用来源")
        if any(source.user_id != user_id for source in active):
            raise ServiceError("not_found", "订阅源不存在")
        if message is not None:
            from module_message import Message

            stored = self.db.get(Message, message.id)
            if stored is None:
                raise ServiceError("not_found", "触发消息不存在")
            self._owned(Conversation, user_id, stored.conversation_id)
        agent_snapshot = {
            key: getattr(profile, key, None)
            for key in (
                "id",
                "name",
                "description",
                "provider",
                "model",
                "api_url",
                "credential_ref",
                "system_prompt",
            )
        }
        source_snapshots = [
            {"id": source.id, "name": source.name, "url": source.url, "enabled": True}
            for source in active
        ]
        task = GenerationTask(
            id=new_id(),
            user_id=user_id,
            requirement=requirement,
            rules_snapshot=deepcopy(rules),
            agent_snapshot=deepcopy(agent_snapshot),
            sources_snapshot=source_snapshots,
            status="pending",
            errors_and_warnings=[],
            started_at=None,
            finished_at=None,
        )
        links = TaskLinks(
            task.id,
            profile.id,
            tuple(s.id for s in active),
            message.id if message is not None else None,
        )
        return task, links


def update_task_state(task: GenerationTask, event: str, issues: list, now: datetime):
    """返回更新后的任务；非法迁移不修改输入对象，调用方负责保存。"""
    state = {
        ("pending", "start"): "running",
        ("running", "success"): "succeeded",
        ("running", "failure"): "failed",
    }.get((task.status, event))
    if state is None:
        raise ValueError("任务状态迁移无效")
    if not isinstance(now, datetime) or not isinstance(issues, list):
        raise ValueError("任务时间或错误警告类型无效")
    copied_issues = deepcopy(issues)
    task.status = state
    task.errors_and_warnings = copied_issues
    if event == "start":
        task.started_at = now
    else:
        task.finished_at = now
    return task
