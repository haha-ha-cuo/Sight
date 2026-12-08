"""清单与条目公开输出，以及暂存于 JSON 的领域快照。"""

from dataclasses import asdict

from module_article import article_to_vo
from moudles_common import iso

from ..dto import DigestGeneration
from ..model import DigestRecord

PUBLIC_FIELDS = (
    "generated_at",
    "mode",
    "demo",
    "overview",
    "articles",
    "sources",
    "warnings",
    "title",
    "task",
)


def generation_to_vo(result: DigestGeneration) -> dict:
    articles = {article.id: article for article in result.articles}
    return {
        "title": result.digest.title,
        "generated_at": iso(result.digest.generated_at),
        "mode": result.mode,
        "demo": result.demo,
        "overview": result.digest.overview,
        "articles": [
            {
                **article_to_vo(articles[item.article_id]),
                "item_id": item.id,
                "summary": item.summary,
                "summary_kind": item.summary_kind,
                "reason": item.reason,
                "score": item.score,
                "position": item.position,
            }
            for item in result.items
        ],
        "sources": result.sources,
        "warnings": result.warnings,
        "task": {
            "id": result.task.id,
            "status": result.task.status,
            "requirement": result.task.requirement,
            "requested_mode": result.task.rules_snapshot["mode"],
            "started_at": iso(result.task.started_at),
            "finished_at": iso(result.task.finished_at),
        },
    }


def generation_to_payload(result: DigestGeneration) -> dict:
    task = asdict(result.task)
    task.update(started_at=iso(result.task.started_at), finished_at=iso(result.task.finished_at))
    digest = asdict(result.digest)
    digest["generated_at"] = iso(result.digest.generated_at)
    articles = [
        {
            **asdict(article),
            "published_at": iso(article.published_at) if article.published_at else None,
            "collected_at": iso(article.collected_at),
        }
        for article in result.articles
    ]
    return {
        **generation_to_vo(result),
        "generation": {
            "version": 1,
            "task": task,
            "digest": digest,
            "articles": articles,
            "items": [asdict(item) for item in result.items],
        },
    }


def digest_detail_to_vo(row: DigestRecord) -> dict:
    # 旧清单仍按已有公开字段读取；领域快照和配置不通过详情接口泄漏。
    return {"id": row.id, **{key: row.payload[key] for key in PUBLIC_FIELDS if key in row.payload}}


def digest_to_vo(row: DigestRecord) -> dict:
    return {
        "id": row.id,
        "overview": row.overview,
        "created_at": iso(row.created_at),
        "count": len(row.payload.get("articles", [])),
        "demo": row.payload.get("demo", False),
    }
