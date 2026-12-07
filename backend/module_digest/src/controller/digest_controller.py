from flask import Blueprint, g, jsonify

from moudles_common import get_service, login_required

from ..service.digest_service import DigestService

digest_api = Blueprint("digest", __name__)


@digest_api.get("/api/digests")
@login_required
def digests():
    return jsonify(digests=get_service(DigestService).list_digests(g.user["id"]))


@digest_api.get("/api/digests/<id>")
@login_required
def digest_detail(id):
    return jsonify(get_service(DigestService).digest_detail(g.user["id"], id))


@digest_api.delete("/api/digests/<id>")
@login_required
def remove_digest(id):
    get_service(DigestService).remove_digest(g.user["id"], id)
    return "", 204
