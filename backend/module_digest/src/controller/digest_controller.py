import asyncio

from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from module_agent import AgentService
from module_source import PRESET_SOURCES, FeedError, normalize_url
from moudles_common import PROVIDER_KEYS, ai_available, get_service, login_required

from ..service.digest_service import DigestService
from ..service.generation_service import generate_digest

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
    try:
        data = request.get_json()
    except (BadRequest, UnsupportedMediaType):
        return jsonify(message="请提交合法的 JSON 对象"), 400
    if not isinstance(data, dict):
        return jsonify(message="请提交 JSON 对象"), 400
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
    config = dict(current_app.config)
    if data.get("agent_id") is not None:
        if not g.user:
            return jsonify(message="请先登录后选择自己的 Agent"), 401
        if not isinstance(data["agent_id"], str):
            return jsonify(message="agent_id 必须是字符串"), 400
        profile = get_service(AgentService).get_agent(g.user["id"], data["agent_id"])
        config.update(
            SIGHT_PROVIDER=profile["provider"],
            SIGHT_MODEL=profile["model"],
            SIGHT_INSTRUCTIONS=profile["system_prompt"],
        )
    if mode == "ai" and not ai_available(config):
        key = PROVIDER_KEYS.get(config["SIGHT_PROVIDER"])
        message = (
            f"AI 摘要尚未配置，请设置 {key} 或使用订阅摘要模式"
            if key
            else "SIGHT_PROVIDER 仅支持 deepseek 或 dashscope"
        )
        return jsonify(message=message), 503
    user_id = g.user["id"] if g.user else None
    if user_id:
        get_service(DigestService).release_for_inference()
    try:
        result = asyncio.run(generate_digest(urls, limit, mode, demo, config))
    except FeedError as exc:
        return jsonify(message=str(exc)), 502
    if user_id:
        result = get_service(DigestService).save_digest(user_id, result)
    return jsonify(result)
