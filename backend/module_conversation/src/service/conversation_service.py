from dataclasses import dataclass

from sqlalchemy import select

from module_agent import AgentProfile
from moudles_common import BaseService

from ..convert.conversation_convert import conversation_to_vo
from ..model import Conversation


@dataclass(frozen=True)
class PreparedTurn:
    """推理前复制的会话数据；不携带 Session 或 ORM 实例。"""

    conversation_id: str
    user_id: str
    revision: int
    title: str
    profile: dict
    history: list[dict]


class ConversationService(BaseService):
    def list_conversations(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(50)
        )
        return [conversation_to_vo(row) for row in rows]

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
        return {"conversation": conversation_to_vo(row), "messages": []}

    def conversation_detail(self, user_id: str, conversation_id: str) -> dict:
        from module_message import Message, message_to_vo

        row = self._owned(Conversation, user_id, conversation_id)
        messages = self.db.scalars(
            select(Message).where(Message.conversation_id == row.id).order_by(Message.position)
        )
        return {
            "conversation": conversation_to_vo(row),
            "messages": [message_to_vo(msg) for msg in messages],
        }

    def remove_conversation(self, user_id: str, conversation_id: str) -> None:
        self._remove(Conversation, user_id, conversation_id)

    def prepare_turn(self, user_id: str, conversation_id: str) -> PreparedTurn:
        from module_message import Message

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
