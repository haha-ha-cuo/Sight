"""用户阅读记录的公共接口。"""

from .src.model import ReadingRecord
from .src.service.reading_service import ReadingService


def register_controllers(app):
    from .src.controller.reading_controller import reading_api

    app.register_blueprint(reading_api)


__all__ = ["ReadingRecord", "ReadingService", "register_controllers"]
