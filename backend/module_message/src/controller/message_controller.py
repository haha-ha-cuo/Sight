import asyncio

from flask import Blueprint, abort, current_app, g, jsonify

from module_conversation import ConversationService
from moudles_common import (
    ai_available,
    get_service,
    json_body,
    login_required,
    reply_to_conversation,
    text_field,
)

from ..service.message_service import MessageService

message_api = Blueprint("message", __name__, url_prefix="/api/message")


@message_api.post("/<id>")
@login_required
def send_message(id):
    content = text_field(json_body(), "content", 6000)
    service = get_service(MessageService)
    turn = get_service(ConversationService).prepare_turn(g.user["id"], id)
    config = dict(current_app.config)
    if not ai_available({**config, "SIGHT_PROVIDER": turn.profile["provider"]}):
        abort(503, description="该 Agent 的模型密钥未配置，请配置后重试")
    try:
        answer = asyncio.run(reply_to_conversation(config, turn.profile, turn.history, content))
    except Exception:
        current_app.logger.warning("Chat model call failed")
        abort(503, description="模型暂不可用，本轮消息尚未保存，请稍后重试")
    return jsonify(service.save_turn(turn, content, answer)), 201
