"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.user_convert import user_to_vo
from .src.model import User
from .src.service.user_service import UserService


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.user_controller import init_accounts

    init_accounts(app)


__all__ = ["User", "user_to_vo", "UserService", "register_controllers"]
