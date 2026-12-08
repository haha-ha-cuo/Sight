from sqlalchemy import select

from moudles_common import BaseService

from ..convert.digest_convert import digest_detail_to_vo, digest_to_vo, generation_to_payload
from ..dto import DigestGeneration
from ..model import DigestRecord


class DigestService(BaseService):
    def save_digest(self, user_id: str, result: DigestGeneration) -> dict:
        record = DigestRecord(
            id=result.digest.id,
            user_id=user_id,
            overview=result.digest.overview,
            payload=generation_to_payload(result),
        )
        self.db.add(record)
        self.db.commit()
        return digest_detail_to_vo(record)

    def list_digests(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(DigestRecord)
            .where(DigestRecord.user_id == user_id)
            .order_by(DigestRecord.created_at.desc())
            .limit(50)
        )
        return [digest_to_vo(row) for row in rows]

    def digest_detail(self, user_id: str, digest_id: str) -> dict:
        row = self._owned(DigestRecord, user_id, digest_id)
        return digest_detail_to_vo(row)

    def remove_digest(self, user_id: str, digest_id: str) -> None:
        self._remove(DigestRecord, user_id, digest_id)
