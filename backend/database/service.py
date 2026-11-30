"""业务服务接口：接收用户标识与普通数据，返回脱离 ORM 的结果。

查询、归属检查、数量限制和事务均在此完成；不依赖 HTTP、模型或采集模块。
调用方负责输入格式校验，并将 ServiceError 映射到协议层错误。
"""

import hashlib
from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash, generate_password_hash

from database.models import (
    AgentProfile,
    Conversation,
    DigestRecord,
    Message,
    RssSource,
    User,
    utcnow,
)


class ServiceError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class PreparedTurn:
    """推理前复制的会话数据；不携带 Session 或 ORM 实例。"""

    conversation_id: str
    user_id: str
    revision: int
    title: str
    profile: dict
    history: list[dict]


class WorkspaceService:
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

    def get_user(self, user_id: str) -> dict | None:
        user = self.db.get(User, user_id)
        return user.public() if user else None

    def register_user(self, username: str, password: str, provider: str, model: str) -> dict:
        user = User(username=username, password_hash=generate_password_hash(password))
        self.db.add(user)
        try:
            self.db.flush()
            self.db.add(
                AgentProfile(user_id=user.id, name="资讯助手", provider=provider, model=model)
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ServiceError("conflict", "用户名已存在") from None
        return user.public()

    def authenticate(self, username: str, password: str) -> dict:
        user = self.db.scalar(select(User).where(User.username == username))
        if user is None or not check_password_hash(user.password_hash, password):
            raise ServiceError("invalid_credentials", "用户名或密码错误")
        return user.public()

    def list_agents(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(AgentProfile)
            .where(AgentProfile.user_id == user_id)
            .order_by(AgentProfile.created_at)
        )
        return [row.public() for row in rows]

    def get_agent(self, user_id: str, agent_id: str) -> dict:
        return self._owned(AgentProfile, user_id, agent_id).public()

    def create_agent(self, user_id: str, fields: dict) -> dict:
        self._check_capacity(AgentProfile, user_id, 20, " Agent")
        profile = AgentProfile(user_id=user_id, **fields)
        self.db.add(profile)
        self.db.commit()
        return profile.public()

    def update_agent(self, user_id: str, agent_id: str, fields: dict) -> dict:
        profile = self._owned(AgentProfile, user_id, agent_id)
        for key in ("name", "provider", "model", "system_prompt"):
            setattr(profile, key, fields[key])
        self.db.commit()
        return profile.public()

    def remove_agent(self, user_id: str, agent_id: str) -> None:
        self._remove(AgentProfile, user_id, agent_id)

    def list_conversations(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(50)
        )
        return [row.public() for row in rows]

    def create_conversation(self, user_id: str, agent_id: str) -> dict:
        profile = self._owned(AgentProfile, user_id, agent_id)
        row = Conversation(
            user_id=user_id,
            agent_id=profile.id,
            agent_name=profile.name,
            provider=profile.provider,
            model=profile.model,
            system_prompt=profile.system_prompt,
        )
        self.db.add(row)
        self.db.commit()
        return {"conversation": row.public(), "messages": []}

    def conversation_detail(self, user_id: str, conversation_id: str) -> dict:
        row = self._owned(Conversation, user_id, conversation_id)
        messages = self.db.scalars(
            select(Message).where(Message.conversation_id == row.id).order_by(Message.position)
        )
        return {"conversation": row.public(), "messages": [msg.public() for msg in messages]}

    def remove_conversation(self, user_id: str, conversation_id: str) -> None:
        self._remove(Conversation, user_id, conversation_id)

    def prepare_turn(self, user_id: str, conversation_id: str) -> PreparedTurn:
        row = self._owned(Conversation, user_id, conversation_id)
        recent = list(
            self.db.scalars(
                select(Message)
                .where(Message.conversation_id == row.id)
                .order_by(Message.position.desc())
                .limit(20)
            )
        )
        history = [{"role": msg.role, "content": msg.content} for msg in reversed(recent)]
        while sum(len(msg["content"]) for msg in history) > 24000:
            history = history[2:]
        turn = PreparedTurn(
            conversation_id=row.id,
            user_id=user_id,
            revision=row.revision,
            title=row.title,
            profile={key: getattr(row, key) for key in ("provider", "model", "system_prompt")},
            history=history,
        )
        self.release_for_inference()
        return turn

    def save_turn(self, turn: PreparedTurn, content: str, answer: str) -> dict:
        changed = self.db.execute(
            update(Conversation)
            .where(
                Conversation.id == turn.conversation_id,
                Conversation.user_id == turn.user_id,
                Conversation.revision == turn.revision,
            )
            .values(
                revision=turn.revision + 2,
                title=content[:40] if turn.revision == 0 else turn.title,
                updated_at=utcnow(),
            ),
            execution_options={"synchronize_session": False},
        )
        if changed.rowcount != 1:
            self.db.rollback()
            raise ServiceError("conflict", "对话已变化，请重新打开后再发送")
        pair = [
            Message(
                conversation_id=turn.conversation_id,
                position=turn.revision + index + 1,
                role=role,
                content=text,
            )
            for index, (role, text) in enumerate((("user", content), ("assistant", answer)))
        ]
        self.db.add_all(pair)
        self.db.flush()
        # 在同一事务内读取新版本，避免提交后再次读取时与删除请求竞争。
        row = self.db.get(Conversation, turn.conversation_id, populate_existing=True)
        result = {"conversation": row.public(), "messages": [msg.public() for msg in pair]}
        self.db.commit()
        return result

    def list_sources(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(RssSource).where(RssSource.user_id == user_id).order_by(RssSource.created_at)
        )
        return [row.public() for row in rows]

    def create_source(self, user_id: str, name: str, normalized_url: str) -> dict:
        self._check_capacity(RssSource, user_id, 50, "订阅")
        row = RssSource(
            user_id=user_id,
            name=name,
            url=normalized_url,
            url_hash=hashlib.sha256(normalized_url.encode()).hexdigest(),
        )
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ServiceError("conflict", "已保存该订阅地址") from None
        return row.public()

    def remove_source(self, user_id: str, source_id: str) -> None:
        self._remove(RssSource, user_id, source_id)

    def save_digest(self, user_id: str, result: dict) -> dict:
        record = DigestRecord(user_id=user_id, overview=result["overview"], payload=result)
        self.db.add(record)
        self.db.commit()
        return {**result, "id": record.id}

    def list_digests(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(DigestRecord)
            .where(DigestRecord.user_id == user_id)
            .order_by(DigestRecord.created_at.desc())
            .limit(50)
        )
        return [row.public() for row in rows]

    def digest_detail(self, user_id: str, digest_id: str) -> dict:
        row = self._owned(DigestRecord, user_id, digest_id)
        return {**row.payload, "id": row.id}

    def remove_digest(self, user_id: str, digest_id: str) -> None:
        self._remove(DigestRecord, user_id, digest_id)
