from dataclasses import asdict

from sqlalchemy import func, select

from module_agent import AgentProfile
from module_article import ArticleRecord
from module_digest_item import DigestItem
from module_source import RssSource
from module_task import TaskRecord, TaskSource
from moudles_common import BaseService

from ..convert.digest_convert import (
    digest_detail_to_vo,
    digest_to_vo,
    generation_to_vo,
    source_result_to_vo,
)
from ..dto import DigestGeneration
from ..model import Digest


class DigestService(BaseService):
    def save_digest(self, user_id: str, result: DigestGeneration) -> dict:
        task = result.task
        profile = task.agent_snapshot
        # 采集期间可能已删除配置或订阅，快照保留，外键只指向仍存在的本人记录。
        agent_id = profile["id"]
        if agent_id:
            agent_id = self.db.scalar(
                select(AgentProfile.id)
                .where(AgentProfile.user_id == user_id, AgentProfile.id == agent_id)
                .with_for_update(read=True)
            )
        source_ids = {row["id"] for row in task.sources_snapshot if row["id"]}
        if source_ids:
            source_ids = set(
                self.db.scalars(
                    select(RssSource.id)
                    .where(RssSource.user_id == user_id, RssSource.id.in_(source_ids))
                    .with_for_update(read=True)
                )
            )
        self.db.add(
            TaskRecord(
                id=task.id,
                user_id=user_id,
                agent_id=agent_id,
                requirement=task.requirement,
                limit=task.rules_snapshot["limit"],
                requested_mode=task.rules_snapshot["mode"],
                demo=task.rules_snapshot["demo"],
                agent_name=profile["name"],
                provider=profile["provider"],
                model=profile["model"],
                system_prompt=profile["system_prompt"],
                status=task.status,
                errors_and_warnings=task.errors_and_warnings,
                started_at=task.started_at,
                finished_at=task.finished_at,
                created_at=task.created_at,
            )
        )
        self.db.flush()
        for position, (source, outcome) in enumerate(
            zip(task.sources_snapshot, result.sources, strict=True), start=1
        ):
            self.db.add(
                TaskSource(
                    task_id=task.id,
                    source_id=source["id"] if source["id"] in source_ids else None,
                    position=position,
                    name=outcome.get("name", source["name"]),
                    url=source["url"],
                    status=outcome["status"],
                    count=outcome["count"],
                    message=outcome.get("message"),
                )
            )
        for article in result.articles:
            record = ArticleRecord(task_id=task.id, **asdict(article))
            if record.source_id not in source_ids:
                record.source_id = None
            self.db.add(record)
        self.db.add(result.digest)
        self.db.flush()
        self.db.add_all(result.items)
        response = {"id": result.digest.id, **generation_to_vo(result)}
        self.db.commit()
        return response

    def list_digests(self, user_id: str) -> list[dict]:
        count = select(func.count()).where(DigestItem.digest_id == Digest.id).scalar_subquery()
        rows = self.db.execute(
            select(Digest, count)
            .where(Digest.user_id == user_id)
            .order_by(Digest.generated_at.desc())
            .limit(50)
        )
        return [digest_to_vo(row, size) for row, size in rows]

    def digest_detail(self, user_id: str, digest_id: str) -> dict:
        digest = self._owned(Digest, user_id, digest_id)
        task = self._owned(TaskRecord, user_id, digest.task_id)
        sources = self.db.scalars(
            select(TaskSource).where(TaskSource.task_id == task.id).order_by(TaskSource.position)
        )
        entries = self.db.execute(
            select(DigestItem, ArticleRecord)
            .join(ArticleRecord, DigestItem.article_id == ArticleRecord.id)
            .where(DigestItem.digest_id == digest.id, ArticleRecord.task_id == task.id)
            .order_by(DigestItem.position)
        )
        detail = digest_detail_to_vo(
            digest,
            task,
            task.requested_mode,
            [source_result_to_vo(row) for row in sources],
            entries,
        )
        return {"id": digest.id, **detail}

    def remove_digest(self, user_id: str, digest_id: str) -> None:
        digest = self._owned(Digest, user_id, digest_id)
        self._remove(TaskRecord, user_id, digest.task_id)
