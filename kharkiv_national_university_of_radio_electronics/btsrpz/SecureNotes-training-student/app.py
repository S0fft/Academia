from __future__ import annotations

import secrets
import logging
from datetime import timedelta
from pathlib import Path

from flask import Flask, g, request
from werkzeug.exceptions import HTTPException

import config
import database

from security import (
    audit_standalone,
    csrf_token,
    handle_not_found,
    handle_unexpected_error,
    load_current_user,
    verify_csrf,
)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    app.config.from_mapping(
        DATABASE_NAME=config.DATABASE_NAME,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=256 * 1024,
    )

    if test_config is not None:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    if app.config["TESTING"]:
        app.config["SECRET_KEY"] = secrets.token_hex(32)
    else:
        app.config["SECRET_KEY"] = config.load_secret_key(app.instance_path)

    database.init_app(app)

    app.before_request(load_current_user)
    app.before_request(verify_csrf)

    app.jinja_env.globals["csrf_token"] = csrf_token

    app.register_error_handler(404, handle_not_found)

    @app.errorhandler(413)
    def request_too_large(_error):
        audit_standalone(
            "WARNING",
            request.endpoint or "unknown",
            "request_too_large",
            subject_id=getattr(g, "user_id", None),
        )

        return "Payload Too Large", 413

    @app.errorhandler(Exception)
    def handle_error(error):
        if isinstance(error, HTTPException):
            return error

        return handle_unexpected_error(error)

    from auth import bp as auth_bp
    from notes import bp as notes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(notes_bp)

    return app


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    create_app().run(host="127.0.0.1", port=5000, debug=False)
