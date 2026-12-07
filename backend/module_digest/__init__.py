"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.digest_convert import digest_to_vo
from .src.model import Digest, DigestRecord
from .src.service.digest_builder import build_digest_objects
from .src.service.digest_service import DigestService
from .src.service.generation_service import generate_digest


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.digest_controller import digest_api

    app.register_blueprint(digest_api)
    from .src.controller.rss_controller import rss_api

    app.register_blueprint(rss_api)


__all__ = [
    "DigestRecord",
    "digest_to_vo",
    "DigestService",
    "generate_digest",
    "register_controllers",
    "Digest",
    "build_digest_objects",
]
