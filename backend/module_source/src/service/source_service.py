import hashlib

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from moudles_common import BaseService, ServiceError

from ..convert.source_convert import source_to_vo
from ..model import RssSource


class SourceService(BaseService):
    def list_sources(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(RssSource).where(RssSource.user_id == user_id).order_by(RssSource.created_at)
        )
        return [source_to_vo(row) for row in rows]

    def create_source(self, user_id: str, name: str, normalized_url: str) -> dict:
        self._check_capacity(RssSource, user_id, 50, "订阅")
        row = RssSource(
            user_id=user_id,
            name=name,
            url=normalized_url,
            url_hash=hashlib.sha256(normalized_url.encode()).hexdigest(),
        )
        self.db.add(row)
        return self._save_source(row)

    def update_source(self, user_id: str, source_id: str, name: str, normalized_url: str) -> dict:
        row = self._owned(RssSource, user_id, source_id)
        row.name = name
        row.url = normalized_url
        row.url_hash = hashlib.sha256(normalized_url.encode()).hexdigest()
        return self._save_source(row)

    def _save_source(self, row: RssSource) -> dict:
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ServiceError("conflict", "已保存该订阅地址") from None
        return source_to_vo(row)

    def remove_source(self, user_id: str, source_id: str) -> None:
        self._remove(RssSource, user_id, source_id)
