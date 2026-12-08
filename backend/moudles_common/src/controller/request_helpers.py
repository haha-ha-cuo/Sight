import secrets
from functools import wraps

from flask import abort, g, request, session
from werkzeug.exceptions import BadRequest, UnsupportedMediaType


def json_body() -> dict:
    try:
        data = request.get_json()
    except (BadRequest, UnsupportedMediaType):
        abort(400, description="请提交合法的 JSON 对象")
    if not isinstance(data, dict):
        abort(400, description="请提交 JSON 对象")
    return data


def text_field(data: dict, name: str, maximum: int, minimum: int = 1) -> str:
    value = data.get(name)
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
        abort(400, description=f"{name} 长度须为 {minimum}–{maximum} 个字符")
    return value.strip()


def login_required(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        if not g.user:
            abort(401, description="请先登录")
        return func(*args, **kwargs)

    return wrapped


def csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(24)
    return session["csrf_token"]


def login_user(user) -> dict:
    session.clear()
    session["user_id"] = user["id"]
    return {"user": user, "csrf_token": csrf_token()}
