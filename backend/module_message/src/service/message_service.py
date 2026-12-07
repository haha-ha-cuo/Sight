from sqlalchemy import update

from module_conversation import Conversation, PreparedTurn, conversation_to_vo
from moudles_common import BaseService, ServiceError, utcnow

from ..convert.message_convert import message_to_vo
from ..model import Message


class MessageService(BaseService):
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
        result = {
            "conversation": conversation_to_vo(row),
            "messages": [message_to_vo(msg) for msg in pair],
        }
        self.db.commit()
        return result
