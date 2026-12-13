from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from module_article import ArticleRecord
from module_task import TaskRecord
from moudles_common import BaseService, ServiceError, utcnow

from ..convert.reading_convert import reading_to_vo
from ..model import ReadingRecord


class ReadingService(BaseService):
    def list_readings(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(ReadingRecord)
            .where(ReadingRecord.user_id == user_id)
            .order_by(ReadingRecord.read_at.desc())
        )
        return [reading_to_vo(row) for row in rows]

    def record_read(
        self, user_id: str, title: str, url: str, source: str, article_id: str | None = None
    ) -> dict:
        if article_id:
            article = self.db.scalar(
                select(ArticleRecord)
                .join(TaskRecord)
                .where(ArticleRecord.id == article_id, TaskRecord.user_id == user_id)
            )
            if article is None or article.url != url:
                raise ServiceError("not_found", "文章不存在")
        query = select(ReadingRecord).where(
            ReadingRecord.user_id == user_id, ReadingRecord.url == url
        )
        row = self.db.scalar(query)
        if row is None:
            row = ReadingRecord(user_id=user_id, url=url)
            self.db.add(row)
        row.title, row.source, row.read_at = title, source, utcnow()
        if article_id:
            row.article_id = article_id
        try:
            self.db.commit()
        except IntegrityError:
            # 多个标签页同时首次打开同一篇文章时，复用已插入的记录。
            self.db.rollback()
            row = self.db.scalar(query)
            if row is None:
                raise
            row.title, row.source, row.read_at = title, source, utcnow()
            if article_id:
                row.article_id = article_id
            self.db.commit()
        return reading_to_vo(row)

    def remove_reading(self, user_id: str, record_id: str) -> None:
        self._remove(ReadingRecord, user_id, record_id)
