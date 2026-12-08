"""T05：将已解析字段构造成文章，不访问网络或数据库。"""

import hashlib
from datetime import datetime

from ..model import Article


def build_article(source_id: str | None, fields: dict, collected_at: datetime) -> Article:
    """输入有效来源、规范化字段和采集时间，返回文章；无效字段抛出 ValueError。"""
    if source_id is not None and (not isinstance(source_id, str) or not source_id):
        raise ValueError("缺少有效来源")
    if not isinstance(collected_at, datetime):
        raise ValueError("采集时间无效")
    title, url = fields.get("title"), fields.get("url")
    summary, published = fields.get("summary", ""), fields.get("published_at")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("文章标题无效")
    if not isinstance(url, str) or not url:
        raise ValueError("文章链接无效")
    if not isinstance(summary, str):
        raise ValueError("订阅摘要类型无效")
    if published is not None and not isinstance(published, datetime):
        raise ValueError("发布时间无效")
    return Article(
        id=hashlib.sha256(url.encode()).hexdigest()[:16],
        source_id=source_id,
        title=title.strip(),
        url=url,
        published_at=published,
        feed_summary=summary,
        collected_at=collected_at,
        source=fields.get("source", ""),
        source_url=fields.get("source_url"),
    )
