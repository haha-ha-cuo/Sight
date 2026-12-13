"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.controller.request_helpers import (
    csrf_token,
    json_body,
    login_required,
    login_user,
    text_field,
)
from .src.errors import ServiceError
from .src.model import URL_TYPE, Base, iso, new_id, utcnow
from .src.service.base_service import BaseService
from .src.service.chat import reply_to_conversation
from .src.service.connection import get_connection
from .src.service.model_factory import PROVIDER_KEYS, ai_available, create_model
from .src.service.store import get_service, get_session, init_schema, init_store


def register_controllers(app):
    from .src.controller.health_controller import health_api

    app.register_blueprint(health_api)


__all__ = [
    "Base",
    "URL_TYPE",
    "new_id",
    "utcnow",
    "iso",
    "ServiceError",
    "BaseService",
    "get_service",
    "get_session",
    "init_schema",
    "init_store",
    "get_connection",
    "PROVIDER_KEYS",
    "create_model",
    "ai_available",
    "reply_to_conversation",
    "json_body",
    "text_field",
    "login_required",
    "csrf_token",
    "login_user",
    "register_controllers",
]
