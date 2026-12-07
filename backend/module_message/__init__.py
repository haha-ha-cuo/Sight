"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.message_convert import message_to_vo
from .src.model import Message
from .src.service.message_service import MessageService


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.message_controller import message_api

    app.register_blueprint(message_api)


__all__ = ["Message", "message_to_vo", "MessageService", "register_controllers"]
