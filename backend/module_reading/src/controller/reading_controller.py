from flask import Blueprint, abort, g, jsonify

from module_source import FeedError, normalize_url
from moudles_common import get_service, json_body, login_required, text_field

from ..service.reading_service import ReadingService

reading_api = Blueprint("reading", __name__, url_prefix="/api/reading")


@reading_api.get("")
@login_required
def list_readings():
    return jsonify(readings=get_service(ReadingService).list_readings(g.user["id"]))


@reading_api.post("")
@login_required
def record_read():
    data = json_body()
    title = text_field(data, "title", 500)
    source = text_field(data, "source", 200)
    article_id = text_field(data, "article_id", 32) if "article_id" in data else None
    try:
        url = normalize_url(text_field(data, "url", 2048))
    except FeedError as exc:
        abort(400, description=str(exc))
    return jsonify(
        reading=get_service(ReadingService).record_read(
            g.user["id"], title, url, source, article_id
        )
    )


@reading_api.delete("/<record_id>")
@login_required
def remove_reading(record_id):
    get_service(ReadingService).remove_reading(g.user["id"], record_id)
    return "", 204
