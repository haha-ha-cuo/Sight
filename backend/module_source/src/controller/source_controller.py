from flask import Blueprint, abort, g, jsonify

from moudles_common import get_service, json_body, login_required, text_field

from ..service.feed_service import FeedError, normalize_url
from ..service.source_service import SourceService

source_api = Blueprint("source", __name__)


@source_api.get("/api/sources")
@login_required
def sources():
    return jsonify(sources=get_service(SourceService).list_sources(g.user["id"]))


@source_api.post("/api/sources")
@login_required
def create_source():
    data = json_body()
    name = text_field(data, "name", 80)
    try:
        url = normalize_url(text_field(data, "url", 2048))
    except FeedError as exc:
        abort(400, description=str(exc))
    return jsonify(source=get_service(SourceService).create_source(g.user["id"], name, url)), 201


@source_api.delete("/api/sources/<id>")
@login_required
def remove_source(id):
    get_service(SourceService).remove_source(g.user["id"], id)
    return "", 204
