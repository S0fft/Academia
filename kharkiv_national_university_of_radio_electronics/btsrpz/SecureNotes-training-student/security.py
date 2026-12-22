import hashlib
import hmac
import secrets
import time
from datetime import datetime, timezone

from flask import abort, current_app, g, request, session

from database import get_db

SESSION_LIFETIME = 1800


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def valid_username(value: str) -> bool:
    return 3 <= len(value) <= 64 and all(c.isalnum() or c in "-_" for c in value)


def valid_registration_password(value: str) -> bool:
    return 12 <= len(value) <= 128


def valid_login_password(value: str) -> bool:
    return 1 <= len(value) <= 128


def valid_note_data(title: str, content: str) -> bool:
    return (
        1 <= len(title) <= 120
        and bool(title.strip())
        and 1 <= len(content) <= 10000
        and bool(content.strip())
    )


def valid_note_id(value: str) -> bool:
    return (
        1 <= len(value) <= 19
        and value.isascii()
        and value.isdecimal()
        and 0 < int(value) <= 9223372036854775807
    )


def audit_event(
    db,
    level,
    operation,
    result,
    *,
    subject_id=None,
    claimed_username=None,
    object_id=None,
    error_code=None,
):
    if claimed_username is not None and not valid_username(claimed_username):
        claimed_username = "[invalid format]"

    db.execute(
        """
        INSERT INTO audit_log
        (event_time, level, subject_id, claimed_username,
         operation, result, object_id, error_code)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            level,
            subject_id,
            claimed_username,
            operation,
            result,
            object_id,
            error_code,
        ),
    )


def audit_standalone(level, operation, result, **fields):
    db = get_db()

    with db:
        audit_event(db, level, operation, result, **fields)


def load_current_user():
    g.user_id = None
    g.username = None
    g.session_expiry = None

    token = session.get("sid")

    if not isinstance(token, str):
        return

    user = (
        get_db()
        .execute(
            """
        SELECT users.id, users.username, sessions.expires_at
        FROM sessions
        JOIN users ON users.id = sessions.user_id
        WHERE sessions.token_hash = ?
          AND sessions.expires_at > ?
        """,
            (token_hash(token), int(time.time())),
        )
        .fetchone()
    )

    if user is None:
        session.clear()
        return

    g.user_id = user["id"]
    g.username = user["username"]
    g.session_expiry = user["expires_at"]


def _current_context_hash():
    if g.user_id is not None:
        token = session.get("sid")
    else:
        token = session.get("csrf_context")

    return token_hash(token) if isinstance(token, str) else None


def _remove_previous_context(db):
    old_token = session.get("sid")
    anonymous = session.get("csrf_context")

    if isinstance(old_token, str):
        key = token_hash(old_token)

        db.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (key,),
        )

        db.execute(
            "DELETE FROM csrf_contexts WHERE context_hash = ?",
            (key,),
        )

    if isinstance(anonymous, str):
        db.execute(
            "DELETE FROM csrf_contexts WHERE context_hash = ?",
            (token_hash(anonymous),),
        )


def start_session(user_id: int):
    db = get_db()
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    expires = now + SESSION_LIFETIME

    with db:
        db.execute("BEGIN IMMEDIATE")

        _remove_previous_context(db)

        db.execute(
            "DELETE FROM sessions WHERE expires_at <= ?",
            (now,),
        )

        db.execute(
            "DELETE FROM csrf_contexts WHERE expires_at <= ?",
            (now,),
        )

        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (token_hash(token), user_id, expires),
        )

        db.execute(
            "INSERT INTO csrf_contexts (context_hash, csrf_token, expires_at) VALUES (?, ?, ?)",
            (
                token_hash(token),
                secrets.token_urlsafe(32),
                expires,
            ),
        )

        audit_event(
            db,
            "INFO",
            "login",
            "success",
            subject_id=user_id,
        )

    session.clear()
    session["sid"] = token
    session.permanent = True


def end_session():
    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        _remove_previous_context(db)

        audit_event(
            db,
            "INFO",
            "logout",
            "success",
            subject_id=g.user_id,
        )

    session.clear()


def csrf_token():
    existing = getattr(g, "csrf_value", None)

    if existing is not None:
        return existing

    now = int(time.time())
    db = get_db()
    key = _current_context_hash()
    row = None

    if key is not None:
        row = db.execute(
            """
            SELECT csrf_token
            FROM csrf_contexts
            WHERE context_hash = ? AND expires_at > ?
            """,
            (key, now),
        ).fetchone()

    if row is not None:
        g.csrf_value = row["csrf_token"]
        return g.csrf_value

    if g.user_id is None:
        context = secrets.token_urlsafe(32)
        session["csrf_context"] = context
        key = token_hash(context)
        expiry = now + SESSION_LIFETIME
    else:
        expiry = g.session_expiry

    candidate = secrets.token_urlsafe(32)

    with db:
        db.execute(
            "DELETE FROM csrf_contexts WHERE expires_at <= ?",
            (now,),
        )

        db.execute(
            """
            INSERT OR IGNORE INTO csrf_contexts
            (context_hash, csrf_token, expires_at)
            VALUES (?, ?, ?)
            """,
            (key, candidate, expiry),
        )

        row = db.execute(
            "SELECT csrf_token FROM csrf_contexts WHERE context_hash = ?",
            (key,),
        ).fetchone()

    g.csrf_value = row["csrf_token"]
    return g.csrf_value


def verify_csrf():
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return

    key = _current_context_hash()
    row = None

    if key is not None:
        row = (
            get_db()
            .execute(
                """
            SELECT csrf_token
            FROM csrf_contexts
            WHERE context_hash = ? AND expires_at > ?
            """,
                (key, int(time.time())),
            )
            .fetchone()
        )

    supplied = request.form.get("csrf_token", "")

    if (
        row is None
        or not supplied.isascii()
        or len(supplied) > 128
        or not hmac.compare_digest(row["csrf_token"], supplied)
    ):
        audit_standalone(
            "WARNING",
            request.endpoint or "unknown",
            "csrf_denied",
            subject_id=g.user_id,
        )

        abort(403)

    g.csrf_value = row["csrf_token"]


def require_note_access(note, owner_only=False):
    user_id = g.user_id

    if note is None or user_id is None:
        abort(404)

    if note["owner_id"] == user_id:
        return note

    if not owner_only:
        permission = (
            get_db()
            .execute(
                "SELECT 1 FROM note_access WHERE note_id = ? AND user_id = ?",
                (note["id"], user_id),
            )
            .fetchone()
        )

        if permission is not None:
            return note

    abort(404)


def handle_not_found(_error):
    audit_standalone(
        "WARNING",
        request.endpoint or "unknown",
        "access_denied_or_missing",
        subject_id=getattr(g, "user_id", None),
    )

    return "Not Found", 404


def handle_unexpected_error(error):
    try:
        db = get_db()
        db.rollback()

        with db:
            audit_event(
                db,
                "ERROR",
                request.endpoint or "unknown",
                "error",
                subject_id=getattr(g, "user_id", None),
                error_code=type(error).__name__,
            )
    except Exception:
        current_app.logger.error("Audit storage unavailable")

    return "Internal Server Error", 500
