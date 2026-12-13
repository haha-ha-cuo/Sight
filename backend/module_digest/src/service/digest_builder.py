"""T03：构造清单及条目，持久化由调用方负责。"""

from module_digest_item import build_digest_item
from moudles_common import new_id

from ..model import Digest


def build_digest_objects(task, articles, result: dict, title: str, now):
    """输入运行中任务和成功结果，返回 digest、items；无效输入抛出 ValueError。"""
    if task.status != "running":
        raise ValueError("任务不处于运行状态")
    by_id = {article.id: article for article in articles}
    if len(by_id) != len(articles):
        raise ValueError("输入文章标识重复")
    selected = result["articles"]
    ids = [entry["id"] for entry in selected]
    if len(ids) != len(set(ids)) or not set(ids) <= set(by_id):
        raise ValueError("清单文章标识无效")
    digest = Digest(
        new_id(),
        task.user_id,
        task.id,
        title,
        result["overview"],
        result.get("mode", "feed"),
        result.get("demo", False),
        now,
    )
    items = [
        build_digest_item(digest, by_id[entry["id"]], entry, position)
        for position, entry in enumerate(selected, start=1)
    ]
    return digest, items
