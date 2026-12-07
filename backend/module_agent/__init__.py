"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.agent_convert import agent_to_vo
from .src.model import AgentProfile
from .src.service.agent_service import AgentService


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.agent_controller import agent_api

    app.register_blueprint(agent_api)


__all__ = ["AgentProfile", "agent_to_vo", "AgentService", "register_controllers"]
