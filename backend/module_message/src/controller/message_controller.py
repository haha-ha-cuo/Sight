import asyncio

from flask import Blueprint, abort, current_app, g, jsonify

from module_conversation import ChatUnavailableError, ConversationFlow
from moudles_common import (
    get_service,
    json_body,
    login_required,
    text_field,
)

message_api = Blueprint("message", __name__, url_prefix="/api/message")


@message_api.post("")
@login_required
def send_message():
    data = json_body()
    conversation_id = text_field(data, "conversation_id", 32)
    content = text_field(data, "content", 6000)
    try:
        result = asyncio.run(
            get_service(ConversationFlow).send(
                g.user["id"], conversation_id, content, dict(current_app.config)
            )
        )
    except ChatUnavailableError as exc:
        abort(503, description=str(exc))
    return jsonify(result), 201
