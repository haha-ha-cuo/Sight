"""单次清单生成的输入快照与运行状态。"""

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from moudles_common import URL_TYPE, Base, new_id, utcnow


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
    created_at: datetime = field(default_factory=utcnow)


class TaskRecord(Base):
    __tablename__ = "GenerationTask"
    __table_args__ = (
        CheckConstraint("清单上限 BETWEEN 1 AND 20"),
        CheckConstraint("请求模式 IN ('feed', 'ai')"),
        CheckConstraint("任务状态 IN ('pending', 'running', 'succeeded', 'failed')"),
    )

    id: Mapped[str] = mapped_column("任务编号", String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column("用户编号", ForeignKey("User.用户编号"), index=True)
    agent_id: Mapped[str | None] = mapped_column(
        "配置编号", ForeignKey("AgentProfile.配置编号", ondelete="SET NULL")
    )
    requirement: Mapped[str] = mapped_column("阅读需求", String(1000))
    limit: Mapped[int] = mapped_column("清单上限")
    requested_mode: Mapped[str] = mapped_column("请求模式", String(8))
    demo: Mapped[bool] = mapped_column("示例标记")
    agent_name: Mapped[str] = mapped_column("配置名称快照", String(60))
    provider: Mapped[str] = mapped_column("供应商快照", String(20))
    model: Mapped[str] = mapped_column("模型快照", String(100))
    system_prompt: Mapped[str] = mapped_column("系统提示词快照", Text)
    status: Mapped[str] = mapped_column("任务状态", String(12))
    errors_and_warnings: Mapped[list[str]] = mapped_column("警告信息", JSON)
    started_at: Mapped[datetime | None] = mapped_column("开始时间")
    finished_at: Mapped[datetime | None] = mapped_column("结束时间")
    created_at: Mapped[datetime] = mapped_column("创建时间")


class TaskSource(Base):
    __tablename__ = "TaskSource"
    __table_args__ = (
        UniqueConstraint("任务编号", "请求顺序"),
        CheckConstraint("请求顺序 BETWEEN 1 AND 5"),
        CheckConstraint("采集结果 IN ('ok', 'error')"),
        CheckConstraint("采集条数 >= 0"),
    )

    id: Mapped[str] = mapped_column("来源记录编号", String(32), primary_key=True, default=new_id)
    task_id: Mapped[str] = mapped_column(
        "任务编号", ForeignKey("GenerationTask.任务编号", ondelete="CASCADE")
    )
    source_id: Mapped[str | None] = mapped_column(
        "订阅编号", ForeignKey("RssSource.订阅编号", ondelete="SET NULL")
    )
    position: Mapped[int] = mapped_column("请求顺序")
    name: Mapped[str] = mapped_column("源名称快照", Text)
    url: Mapped[str] = mapped_column("源地址快照", URL_TYPE)
    status: Mapped[str] = mapped_column("采集结果", String(8))
    count: Mapped[int] = mapped_column("采集条数")
    message: Mapped[str | None] = mapped_column("错误说明", Text)
