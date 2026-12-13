"""生成与历史详情共用公开字段白名单。"""

from module_article import article_to_vo
from moudles_common import iso

from ..dto import DigestGeneration
from ..model import Digest


def generation_to_vo(result: DigestGeneration) -> dict:
    articles = {article.id: article for article in result.articles}
    return digest_detail_to_vo(
        result.digest,
        result.task,
        result.task.rules_snapshot["mode"],
        result.sources,
        [(item, articles[item.article_id]) for item in result.items],
    )


def source_result_to_vo(row) -> dict:
    result = {"url": row.url, "status": row.status, "count": row.count}
    if row.status == "ok":
        result["name"] = row.name
    else:
        result["message"] = row.message
    return result


def digest_detail_to_vo(digest, task, requested_mode, sources, entries) -> dict:
    return {
        "title": digest.title,
        "generated_at": iso(digest.generated_at),
        "mode": digest.mode,
        "demo": digest.demo,
        "overview": digest.overview,
        "articles": [
            {
                **article_to_vo(article),
                "title": item.title_snapshot,
                "url": item.link_snapshot,
                "item_id": item.id,
                "summary": item.summary,
                "summary_kind": item.summary_kind,
                "reason": item.reason,
                "score": item.score,
                "position": item.position,
            }
            for item, article in entries
        ],
        "sources": sources,
        "warnings": task.errors_and_warnings,
        "task": {
            "id": task.id,
            "status": task.status,
            "requirement": task.requirement,
            "requested_mode": requested_mode,
            "started_at": iso(task.started_at),
            "finished_at": iso(task.finished_at),
        },
    }


def digest_to_vo(row: Digest, count: int) -> dict:
    return {
        "id": row.id,
        "overview": row.overview,
        "created_at": iso(row.generated_at),
        "count": count,
        "demo": row.demo,
    }
