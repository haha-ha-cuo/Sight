"""固化已授权的生成输入并控制运行状态，不访问数据库。"""

from copy import deepcopy
from datetime import datetime

from moudles_common import new_id

from ..model import GenerationTask


def create_task(user_id, requirement, rules, profile, sources):
    """配置和订阅归属由调用用例校验；快照仅复制业务字段。"""
    return GenerationTask(
        id=new_id(),
        user_id=user_id,
        requirement=requirement,
        rules_snapshot=deepcopy(rules),
        agent_snapshot={
            key: profile.get(key) for key in ("id", "name", "provider", "model", "system_prompt")
        },
        sources_snapshot=[
            {key: source.get(key) for key in ("id", "name", "url")} for source in sources
        ],
        status="pending",
        errors_and_warnings=[],
        started_at=None,
        finished_at=None,
    )


def update_task_state(task: GenerationTask, event: str, issues: list, now: datetime):
    """非法迁移不修改任务；失败任务当前仅保留于请求内，不提供重试队列。"""
    state = {
        ("pending", "start"): "running",
        ("running", "success"): "succeeded",
        ("running", "failure"): "failed",
    }.get((task.status, event))
    if state is None:
        raise ValueError("任务状态迁移无效")
    if not isinstance(now, datetime) or not isinstance(issues, list):
        raise ValueError("任务时间或错误警告类型无效")
    task.errors_and_warnings = deepcopy(issues)
    task.status = state
    if event == "start":
        task.started_at = now
    else:
        task.finished_at = now
    return task
