import asyncio

from flask import Blueprint, abort, current_app, g, jsonify

from agent.chat import reply_to_conversation
from agent.config import PROVIDER_KEYS, ai_available
from agent.tools import FeedError, normalize_url
from api.accounts import json_body, login_required, text_field
from database.store import get_service

workspace_api = Blueprint("workspace", __name__)


def agent_fields(data: dict) -> dict:
    provider = text_field(data, "provider", 20)
    if provider not in PROVIDER_KEYS:
        abort(400, description="provider 仅支持 deepseek 或 dashscope")
    return {
        "name": text_field(data, "name", 60),
        "provider": provider,
        "model": text_field(data, "model", 100),
        "system_prompt": text_field(data, "system_prompt", 4000),
    }


@workspace_api.get("/api/agents")
@login_required
def agents():
    return jsonify(agents=get_service().list_agents(g.user["id"]))


@workspace_api.post("/api/agents")
@login_required
def create_agent():
    fields = agent_fields(json_body())
    return jsonify(agent=get_service().create_agent(g.user["id"], fields)), 201


@workspace_api.put("/api/agents/<id>")
@login_required
def update_agent(id):
    fields = agent_fields(json_body())
    return jsonify(agent=get_service().update_agent(g.user["id"], id, fields))


@workspace_api.delete("/api/agents/<id>")
@login_required
def remove_agent(id):
    get_service().remove_agent(g.user["id"], id)
    return "", 204


@workspace_api.get("/api/conversations")
@login_required
def conversations():
    return jsonify(conversations=get_service().list_conversations(g.user["id"]))


@workspace_api.post("/api/conversations")
@login_required
def create_conversation():
    agent_id = text_field(json_body(), "agent_id", 32)
    return jsonify(get_service().create_conversation(g.user["id"], agent_id)), 201


@workspace_api.get("/api/conversations/<id>")
@login_required
def conversation_detail(id):
    return jsonify(get_service().conversation_detail(g.user["id"], id))


@workspace_api.delete("/api/conversations/<id>")
@login_required
def remove_conversation(id):
    get_service().remove_conversation(g.user["id"], id)
    return "", 204


@workspace_api.post("/api/conversations/<id>/messages")
@login_required
def send_message(id):
    content = text_field(json_body(), "content", 6000)
    service = get_service()
    turn = service.prepare_turn(g.user["id"], id)
    config = dict(current_app.config)
    if not ai_available({**config, "SIGHT_PROVIDER": turn.profile["provider"]}):
        abort(503, description="该 Agent 的模型密钥未配置，请配置后重试")
    try:
        answer = asyncio.run(reply_to_conversation(config, turn.profile, turn.history, content))
    except Exception:
        current_app.logger.warning("Chat model call failed")
        abort(503, description="模型暂不可用，本轮消息尚未保存，请稍后重试")
    return jsonify(service.save_turn(turn, content, answer)), 201


@workspace_api.get("/api/sources")
@login_required
def sources():
    return jsonify(sources=get_service().list_sources(g.user["id"]))


@workspace_api.post("/api/sources")
@login_required
def create_source():
    data = json_body()
    name = text_field(data, "name", 80)
    try:
        url = normalize_url(text_field(data, "url", 2048))
    except FeedError as exc:
        abort(400, description=str(exc))
    return jsonify(source=get_service().create_source(g.user["id"], name, url)), 201


@workspace_api.delete("/api/sources/<id>")
@login_required
def remove_source(id):
    get_service().remove_source(g.user["id"], id)
    return "", 204


@workspace_api.get("/api/digests")
@login_required
def digests():
    return jsonify(digests=get_service().list_digests(g.user["id"]))


@workspace_api.get("/api/digests/<id>")
@login_required
def digest_detail(id):
    return jsonify(get_service().digest_detail(g.user["id"], id))


@workspace_api.delete("/api/digests/<id>")
@login_required
def remove_digest(id):
    get_service().remove_digest(g.user["id"], id)
    return "", 204
