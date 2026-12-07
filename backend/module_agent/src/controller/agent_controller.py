from flask import Blueprint, abort, g, jsonify

from moudles_common import PROVIDER_KEYS, get_service, json_body, login_required, text_field

from ..service.agent_service import AgentService

agent_api = Blueprint("agent", __name__)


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


@agent_api.get("/api/agents")
@login_required
def agents():
    return jsonify(agents=get_service(AgentService).list_agents(g.user["id"]))


@agent_api.post("/api/agents")
@login_required
def create_agent():
    fields = agent_fields(json_body())
    return jsonify(agent=get_service(AgentService).create_agent(g.user["id"], fields)), 201


@agent_api.put("/api/agents/<id>")
@login_required
def update_agent(id):
    fields = agent_fields(json_body())
    return jsonify(agent=get_service(AgentService).update_agent(g.user["id"], id, fields))


@agent_api.delete("/api/agents/<id>")
@login_required
def remove_agent(id):
    get_service(AgentService).remove_agent(g.user["id"], id)
    return "", 204
