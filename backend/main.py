import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import module_agent
import module_conversation
import module_digest
import module_message
import module_reading
import module_source
import module_user
import moudles_common
from moudles_common import ServiceError, init_store


def create_app(test_config: dict | None = None) -> Flask:
    load_dotenv(Path(__file__).with_name(".env"))
    provider = os.getenv("SIGHT_PROVIDER", "deepseek").strip().lower()
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config.from_mapping(
        MAX_CONTENT_LENGTH=64 * 1024,
        SECRET_KEY=os.getenv("SIGHT_SECRET_KEY"),
        DATABASE_URL=None,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SIGHT_PROVIDER=provider,
        DEEPSEEK_API_KEY=os.getenv("DEEPSEEK_API_KEY", "").strip(),
        DASHSCOPE_API_KEY=os.getenv("DASHSCOPE_API_KEY", "").strip(),
        SIGHT_MODEL=os.getenv(
            "SIGHT_MODEL", "deepseek-flash" if provider == "deepseek" else "qwen-plus"
        ).strip(),
        MYSQL_HOST=os.getenv("MYSQL_HOST", "127.0.0.1"),
        MYSQL_PORT=int(os.getenv("MYSQL_PORT", "3306")),
        MYSQL_USER=os.getenv("MYSQL_USER", "root"),
        MYSQL_PASSWORD=os.getenv("MYSQL_PASSWORD", ""),
        MYSQL_DATABASE=os.getenv("MYSQL_DATABASE", "sight"),
    )
    if test_config:
        app.config.update(test_config)
    init_store(app)
    for module in (
        module_user,
        module_agent,
        module_reading,
        module_source,
        module_conversation,
        module_message,
        module_digest,
        moudles_common,
    ):
        module.register_controllers(app)

    @app.errorhandler(ServiceError)
    def service_error(error):
        status = {"not_found": 404, "conflict": 409, "limit": 400, "invalid_credentials": 401}
        return jsonify(message=str(error)), status[error.code]

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(message=error.description), error.code

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001)
