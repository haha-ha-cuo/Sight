"""模块公共接口；跨模块调用仅从此处导入。"""

from .src.model import DigestItem
from .src.service.digest_item_service import build_digest_item

__all__ = ["DigestItem", "build_digest_item"]
