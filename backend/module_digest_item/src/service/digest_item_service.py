"""T04：由文章和筛选结果构造清单条目。"""

import math

from moudles_common import new_id

from ..model import DigestItem


def build_digest_item(digest, article, entry: dict, position: int) -> DigestItem:
    """返回独立条目快照；不修改文章或持久化部分结果。"""
    if entry.get("id") != article.id:
        raise ValueError("条目与文章不匹配")
    if type(position) is not int or position < 1:
        raise ValueError("排序位置无效")
    summary, reason, score = entry.get("summary"), entry.get("reason", ""), entry.get("score")
    if not isinstance(summary, str) or not isinstance(reason, str):
        raise ValueError("摘要或筛选理由类型无效")
    if score is not None and (
        type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 100
    ):
        raise ValueError("相关性评分必须为 0–100 的有限数值")
    return DigestItem(
        new_id(),
        digest.id,
        article.id,
        article.title,
        article.url,
        summary,
        reason,
        score,
        position,
        entry.get("summary_kind", "feed"),
    )
