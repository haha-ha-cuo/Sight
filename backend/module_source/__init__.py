"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.convert.source_convert import source_to_vo
from .src.model import RssSource
from .src.service.feed_service import (
    PRESET_SOURCES,
    FeedError,
    fetch_feed,
    normalize_url,
    parse_feed,
    rss_tool,
)
from .src.service.source_service import SourceService
from .src.service.subscription_tools import SubscriptionTools


def register_controllers(app):
    """应用装配时注册本模块 HTTP 入口。"""
    from .src.controller.source_controller import source_api

    app.register_blueprint(source_api)


__all__ = [
    "RssSource",
    "source_to_vo",
    "SourceService",
    "SubscriptionTools",
    "PRESET_SOURCES",
    "FeedError",
    "normalize_url",
    "fetch_feed",
    "parse_feed",
    "rss_tool",
    "register_controllers",
]
