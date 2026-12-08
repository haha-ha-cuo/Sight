"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.conversation_convert import conversation_to_vo
from .src.model import Conversation
from .src.service.conversation_flow import ChatUnavailableError, ConversationFlow
from .src.service.conversation_service import ConversationService, PreparedTurn


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.conversation_controller import conversation_api

    app.register_blueprint(conversation_api)


__all__ = [
    "Conversation",
    "conversation_to_vo",
    "ConversationService",
    "ConversationFlow",
    "ChatUnavailableError",
    "PreparedTurn",
    "register_controllers",
]
