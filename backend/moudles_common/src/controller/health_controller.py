import pymysql
from flask import Blueprint, current_app, jsonify

from ..service.connection import get_connection

health_api = Blueprint("health", __name__, url_prefix="/api/health")


@health_api.get("")
def health():
    return jsonify(status="ok", message="Sight 后端运行正常")


@health_api.get("/db")
def database_health():
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 AS connected")
                cursor.fetchone()
    except pymysql.MySQLError:
        current_app.logger.warning("MySQL health check failed")
        return jsonify(status="error", message="MySQL 连接失败，请检查服务和配置"), 503
    return jsonify(status="ok", message="MySQL 连接正常")
