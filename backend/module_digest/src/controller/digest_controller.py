import asyncio

from flask import Blueprint, current_app, g, jsonify

from module_source import PRESET_SOURCES, FeedError, normalize_url
from moudles_common import PROVIDER_KEYS, ai_available, get_service, json_body, login_required

from ..service.digest_generation_service import DigestGenerationService, DigestUnavailableError
from ..service.digest_service import DigestService

digest_api = Blueprint("digest", __name__, url_prefix="/api/digest")


@digest_api.get("")
@login_required
def digests():
    return jsonify(digests=get_service(DigestService).list_digests(g.user["id"]))


@digest_api.get("/<id>")
@login_required
def digest_detail(id):
    return jsonify(get_service(DigestService).digest_detail(g.user["id"], id))


@digest_api.delete("/<id>")
@login_required
def remove_digest(id):
    get_service(DigestService).remove_digest(g.user["id"], id)
    return "", 204


@digest_api.get("/config")
def rss_config():
    return jsonify(
        sources=PRESET_SOURCES,
        ai_available=ai_available(current_app.config),
        provider=current_app.config["SIGHT_PROVIDER"],
        model=current_app.config["SIGHT_MODEL"],
        providers={
            provider: bool(current_app.config[key]) for provider, key in PROVIDER_KEYS.items()
        },
        max_sources=5,
        max_articles=20,
    )


@digest_api.post("")
def create_digest():
    data = json_body()
    urls = data.get("urls", [])
    limit = data.get("limit", 10)
    mode = data.get("mode", "feed")
    demo = data.get("demo", False)
    if type(limit) is not int or not 1 <= limit <= 20:
        return jsonify(message="条数必须是 1–20 之间的整数"), 400
    if not isinstance(mode, str) or mode not in {"feed", "ai"}:
        return jsonify(message="mode 仅支持 feed 或 ai"), 400
    if type(demo) is not bool:
        return jsonify(message="demo 必须是布尔值"), 400
    if (
        not isinstance(urls, list)
        or len(urls) > 5
        or any(not isinstance(url, str) or len(url) > 2048 for url in urls)
        or (not demo and not urls)
    ):
        return jsonify(message="请提供 1–5 个 RSS/Atom 地址"), 400
    try:
        urls = list(dict.fromkeys(normalize_url(url) for url in urls))
    except FeedError as exc:
        return jsonify(message=str(exc)), 400
    agent_id = data.get("agent_id")
    if agent_id is not None:
        if not g.user:
            return jsonify(message="请先登录后选择自己的 Agent"), 401
        if not isinstance(agent_id, str) or not 1 <= len(agent_id) <= 32:
            return jsonify(message="agent_id 必须为 1–32 字符的字符串"), 400
    requirement = data.get("requirement", "")
    if not isinstance(requirement, str) or len(requirement.strip()) > 1000:
        return jsonify(message="阅读需求必须为不超过 1000 字的字符串"), 400
    requirement = requirement.strip()
    if requirement and mode != "ai":
        return jsonify(message="按阅读需求筛选需要选择 AI 模式"), 400
    try:
        result = asyncio.run(
            get_service(DigestGenerationService).create_digest(
                g.user["id"] if g.user else None,
                urls,
                limit,
                mode,
                demo,
                agent_id,
                requirement,
                dict(current_app.config),
            )
        )
    except FeedError as exc:
        return jsonify(message=str(exc)), 502
    except DigestUnavailableError as exc:
        return jsonify(message=str(exc)), 503
    return jsonify(result)
