import re
from hmac import compare_digest

from flask import Blueprint, abort, current_app, g, jsonify, request, session

from moudles_common import csrf_token, get_service, json_body, login_user, text_field

from ..service.user_service import UserService

accounts_api = Blueprint("accounts", __name__)


def init_accounts(app):
    @app.before_request
    def account_context():
        g.user = None
        user_id = session.get("user_id")
        if user_id:
            g.user = get_service(UserService).get_user(user_id)
            if g.user is None:
                session.clear()
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and (
            request.path.startswith(
                ("/api/auth/", "/api/agents", "/api/conversations", "/api/sources")
            )
            or (g.user and request.path.startswith("/api/digests"))
        ):
            expected = session.get("csrf_token", "")
            supplied = request.headers.get("X-CSRF-Token", "")
            if not expected or not compare_digest(expected.encode(), supplied.encode()):
                abort(403, description="页面会话已变化，请刷新后重试")

    app.register_blueprint(accounts_api)


@accounts_api.get("/api/auth/me")
def me():
    return jsonify(user=g.user if g.user else None, csrf_token=csrf_token())


@accounts_api.post("/api/auth/register")
def register():
    data = json_body()
    username = text_field(data, "username", 32, 3).lower()
    if not re.fullmatch(r"[a-z0-9_]+", username):
        abort(400, description="用户名使用 3–32 位英文字母、数字或下划线")
    password = data.get("password")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        abort(400, description="密码长度须为 8–128 个字符")
    user = get_service(UserService).register_user(
        username, password, current_app.config["SIGHT_PROVIDER"], current_app.config["SIGHT_MODEL"]
    )
    return jsonify(login_user(user)), 201


@accounts_api.post("/api/auth/login")
def login():
    data = json_body()
    username = text_field(data, "username", 32, 3).lower()
    password = data.get("password")
    if not isinstance(password, str) or len(password) > 128:
        abort(400, description="请输入有效密码")
    user = get_service(UserService).authenticate(username, password)
    return jsonify(login_user(user))


@accounts_api.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify(user=None, csrf_token=csrf_token())
