"""单次任务：采集文章、筛选与摘要、构造清单及条目；不访问数据库。"""

import asyncio
import logging
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from agentscope.message import Msg, TextBlock

from module_article import article_to_vo
from module_source import FeedError, fetch_feed, parse_feed
from module_task import GenerationTask, update_task_state

from ..dto import DigestGeneration, DigestSummary
from .agent_factory import create_rss_agent
from .digest_builder import build_digest_objects

logger = logging.getLogger(__name__)


async def generate_digest(task: GenerationTask, config: dict) -> DigestGeneration:
    """执行已固化输入的任务；失败任务仅在当前请求内标记，不建立后台队列。"""
    update_task_state(task, "start", [], datetime.now(UTC))
    try:
        generation = await _generate(task, config)
    except Exception as exc:
        issue = str(exc) if isinstance(exc, FeedError) else "清单生成失败"
        update_task_state(task, "failure", [issue], datetime.now(UTC))
        raise
    update_task_state(task, "success", generation.warnings, datetime.now(UTC))
    return generation


async def _generate(task: GenerationTask, config: dict) -> DigestGeneration:
    limit = task.rules_snapshot["limit"]
    mode = task.rules_snapshot["mode"]
    demo = task.rules_snapshot["demo"]
    sources, articles, warnings = [], [], []
    # 候选集独立于最终展示数，最多 20 篇，按来源顺序稳定去重。
    if demo:
        result = parse_feed(
            (Path(__file__).parents[2] / "demo.xml").read_bytes(), "https://example.com/", 20
        )
        batches = [(task.sources_snapshot[0], result)]
    else:
        results = await asyncio.gather(
            *(fetch_feed(source["url"], 20) for source in task.sources_snapshot),
            return_exceptions=True,
        )
        batches = list(zip(task.sources_snapshot, results, strict=True))
    seen = set()
    for source, result in batches:
        url = source["url"]
        if isinstance(result, Exception):
            if not isinstance(result, FeedError):
                logger.error("Unexpected RSS error", exc_info=result)
            message = str(result) if isinstance(result, FeedError) else "信息源处理失败"
            sources.append({"url": url, "status": "error", "message": message, "count": 0})
            warnings.append(f"{url}：{message}")
            continue
        name, collected = result
        sources.append({"url": url, "name": name, "status": "ok", "count": len(collected)})
        for article in collected:
            if article.url not in seen:
                seen.add(article.url)
                articles.append(
                    replace(article, source_id=source["id"], source_url=None if demo else url)
                )
    if not any(source["status"] == "ok" for source in sources):
        raise FeedError("所有信息源均抓取失败。" + "；".join(warnings))
    articles = articles[:20]
    selected = [article_to_vo(article) for article in articles[:limit]]
    overview = f"本次读取 {len(sources)} 个信息源，去重后展示 {len(selected)} 条内容。"
    actual_mode = "feed"
    if mode == "ai" and articles:
        try:
            agent = create_rss_agent(config, articles)
            prompt = (
                f"请按阅读需求选择并排序最多 {limit} 篇文章，生成中文摘要和入选理由。"
                f"没有符合需求的文章时返回空清单并说明。阅读需求：{task.requirement or '综合重要资讯'}"
            )
            async with asyncio.timeout(90):
                reply = await agent.reply(
                    Msg(name="user", role="user", content=[TextBlock(text=prompt)]),
                    structured_schema=DigestSummary,
                )
            summary = DigestSummary.model_validate(reply.structured_output)
            ids = [item.article_id for item in summary.articles]
            if (
                len(ids) > limit
                or len(ids) != len(set(ids))
                or not set(ids) <= {article.id for article in articles}
                or not summary.overview.strip()
                or any(
                    not item.summary.strip() or not item.reason.strip() for item in summary.articles
                )
            ):
                raise ValueError("筛选结果包含无效文章或内容")
            selected = [
                {
                    "id": item.article_id,
                    "summary": item.summary.strip(),
                    "reason": item.reason.strip(),
                    "score": item.score,
                    "summary_kind": "ai",
                }
                for item in summary.articles
            ]
            overview = summary.overview.strip()
            actual_mode = "ai"
        except Exception:
            logger.warning("AI selection failed; returning feed summaries")
            warnings.append("AI 筛选与摘要暂不可用，已按来源顺序展示订阅摘要，未执行偏好筛选。")
    now = datetime.now(UTC)
    digest, items = build_digest_objects(
        task,
        articles,
        {"articles": selected, "overview": overview, "mode": actual_mode, "demo": demo},
        task.requirement[:80] or "资讯阅读清单",
        now,
    )
    return DigestGeneration(task, digest, articles, items, sources, warnings)
