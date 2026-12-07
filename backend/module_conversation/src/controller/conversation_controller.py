from flask import Blueprint, g, jsonify

from moudles_common import get_service, json_body, login_required, text_field

from ..service.conversation_service import ConversationService

conversation_api = Blueprint("conversation", __name__)


@conversation_api.get("/api/conversations")
@login_required
def conversations():
    return jsonify(conversations=get_service(ConversationService).list_conversations(g.user["id"]))


@conversation_api.post("/api/conversations")
@login_required
def create_conversation():
    agent_id = text_field(json_body(), "agent_id", 32)
    return jsonify(
        get_service(ConversationService).create_conversation(g.user["id"], agent_id)
    ), 201


@conversation_api.get("/api/conversations/<id>")
@login_required
def conversation_detail(id):
    return jsonify(get_service(ConversationService).conversation_detail(g.user["id"], id))


@conversation_api.delete("/api/conversations/<id>")
@login_required
def remove_conversation(id):
    get_service(ConversationService).remove_conversation(g.user["id"], id)
    return "", 204
