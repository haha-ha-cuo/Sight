from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..errors import ServiceError


class BaseService:
    def __init__(self, db: Session):
        self.db = db

    def _owned(self, model, user_id: str, record_id: str):
        row = self.db.scalar(select(model).where(model.id == record_id, model.user_id == user_id))
        if row is None:
            raise ServiceError("not_found", "记录不存在")
        return row

    def _remove(self, model, user_id: str, record_id: str) -> None:
        self.db.delete(self._owned(model, user_id, record_id))
        self.db.commit()

    def _check_capacity(self, model, user_id: str, maximum: int, label: str) -> None:
        count = self.db.scalar(
            select(func.count()).select_from(model).where(model.user_id == user_id)
        )
        if count >= maximum:
            raise ServiceError("limit", f"原型最多保存 {maximum} 个{label}")

    def release_for_inference(self) -> None:
        """结束读取事务，避免外部采集或模型调用期间持有数据库事务。"""
        self.db.commit()
