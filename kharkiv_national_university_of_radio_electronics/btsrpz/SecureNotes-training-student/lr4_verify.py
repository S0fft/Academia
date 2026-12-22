import re
import secrets
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import check_password_hash

from app import create_app
from config import load_secret_key
from database import get_db
from notes import get_note
from security import token_hash

A = {"username": "alice", "password": "TrainingPass1!"}
B = {"username": "bob", "password": "TrainingPass2!"}

MARKER = "PRIVATE-LR4-TEST-CONTENT"
checks = 0


def check(label, condition):
    global checks
    if not condition:
        raise AssertionError(label)
    checks += 1


def token(client, path="/"):
    response = client.get(path)
    match = re.search(
        r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True)
    )
    assert response.status_code == 200 and match
    return match.group(1)


def post(client, route, payload=None, form="/"):
    return client.post(
        route, data={**(payload or {}), "csrf_token": token(client, form)}
    )


def login(client, credentials):
    return post(client, "/login", credentials, form="/login")


def snapshot(app):
    with app.app_context():
        db = get_db()
        return (
            [tuple(r) for r in db.execute("SELECT * FROM notes ORDER BY id")],
            [
                tuple(r)
                for r in db.execute(
                    "SELECT * FROM note_access ORDER BY note_id, user_id"
                )
            ],
        )


def ids(app, table):
    assert table in {"users", "notes"}

    sql = (
        "SELECT COUNT(*) FROM users"
        if table == "users"
        else "SELECT COUNT(*) FROM notes"
    )

    with app.app_context():
        return get_db().execute(sql).fetchone()[0]


def report(group, start):
    print(f"{group}: PASS ({checks - start} checks)")


def main():
    with TemporaryDirectory() as directory:
        app = create_app(
            {
                "TESTING": True,
                "DATABASE_NAME": str(Path(directory) / "lab4_verify.sqlite3"),
            }
        )

        a = app.test_client()
        b = app.test_client()

        # DEF-01: SQL query parameterization

        start = checks

        with app.app_context():
            check("valid lookup", get_note("1") is not None)
            check("malformed identifier", get_note("not'a-number") is None)

        report("DEF-01", start)

        # DEF-02: Object-level authorization

        start = checks

        check("alice login", login(a, A).status_code == 302)
        check("bob login", login(b, B).status_code == 302)

        check(
            "owner creates note",
            post(a, "/notes/new", {"title": "Shared", "content": MARKER}).status_code
            == 302,
        )

        check(
            "owner shares note",
            post(a, "/notes/2/share", {"username": "bob"}).status_code == 302,
        )

        page = b.get("/").data

        check("private note hidden", b'href="/notes/1"' not in page)
        check("shared note listed", b'href="/notes/2"' in page)

        check("private read denied", b.get("/notes/1").status_code == 404)
        check("shared read allowed", b.get("/notes/2").status_code == 200)
        check("shared edit denied", b.get("/notes/2/edit").status_code == 404)

        check("owner controls hidden", b"/notes/2/delete" not in b.get("/notes/2").data)

        old = snapshot(app)

        for route, data in [
            ("/notes/2/edit", {"title": "Changed", "content": "Changed"}),
            ("/notes/2/share", {"username": "alice"}),
            ("/notes/2/revoke", {"username": "bob"}),
            ("/notes/2/delete", {}),
        ]:
            check("operation denied " + route, post(b, route, data).status_code == 404)

        check("denied operations preserve data", snapshot(app) == old)

        check(
            "owner edit",
            post(
                a, "/notes/2/edit", {"title": "Shared", "content": MARKER + " updated"}
            ).status_code
            == 302,
        )

        check(
            "owner revoke",
            post(a, "/notes/2/revoke", {"username": "bob"}).status_code == 302,
        )

        check("revocation immediate", b.get("/notes/2").status_code == 404)

        check(
            "owner grants again",
            post(a, "/notes/2/share", {"username": "bob"}).status_code == 302,
        )

        report("DEF-02", start)

        # DEF-03: Password storage

        start = checks

        with app.app_context():
            rows = get_db().execute("SELECT password FROM users").fetchall()

            check(
                "password hashes",
                all(r[0].startswith("scrypt:32768:8:3$") for r in rows),
            )

            h = (
                get_db()
                .execute("SELECT password FROM users WHERE username = ?", ("alice",))
                .fetchone()[0]
            )

            check("correct password", check_password_hash(h, A["password"]))
            check("wrong password", not check_password_hash(h, "WrongPassword123!"))

        report("DEF-03", start)

        # DEF-04: HTML escaping

        start = checks

        check(
            "markup note creation",
            post(
                a, "/notes/new", {"title": "Markup", "content": "<b>TEST</b>"}
            ).status_code
            == 302,
        )

        content = a.get("/notes/3").data

        check(
            "HTML escaped",
            b"&lt;b&gt;TEST&lt;/b&gt;" in content and b"<b>TEST</b>" not in content,
        )

        report("DEF-04", start)

        # DEF-05: Secret key configuration

        start = checks

        conf = Path(directory) / "config_check"
        conf.mkdir()

        for content in [None, "invalid"]:
            if content is not None:
                (conf / "secret.key").write_text(content, encoding="ascii")

            try:
                load_secret_key(str(conf))
            except RuntimeError:
                check("bad configuration rejected", True)
            else:
                check("bad configuration rejected", False)

        key = secrets.token_hex(32)

        (conf / "secret.key").write_text(key, encoding="ascii")

        check("local secret loaded", load_secret_key(str(conf)) == key)

        report("DEF-05", start)

        # DEF-06: Server-side session management

        start = checks

        c = app.test_client()
        response = login(c, A)
        header = response.headers.get("Set-Cookie", "")

        check("cookie flags", "HttpOnly" in header and "SameSite=Lax" in header)

        with c.session_transaction() as state:
            sid1 = state["sid"]

            check(
                "identity not stored in cookie",
                "user_id" not in state and "username" not in state,
            )

        with app.app_context():
            expiry = (
                get_db()
                .execute(
                    "SELECT expires_at FROM sessions WHERE token_hash = ?",
                    (token_hash(sid1),),
                )
                .fetchone()[0]
            )

        check("session lifetime", 0 < expiry - int(time.time()) <= 1800)

        old_cookie = c.get_cookie("session").value

        check("reauthentication", login(c, A).status_code == 302)

        with c.session_transaction() as state:
            sid2 = state["sid"]

        check("session rotation", sid1 != sid2)

        replay = app.test_client()
        replay.set_cookie("session", old_cookie)

        check("old session invalid", replay.get("/").status_code == 302)

        cookie = c.get_cookie("session").value

        check("logout", post(c, "/logout").status_code == 302)

        replay = app.test_client()
        replay.set_cookie("session", cookie)

        check("logged-out session rejected", replay.get("/").status_code == 302)

        login(c, A)

        with c.session_transaction() as state:
            sid3 = state["sid"]

        with app.app_context():
            db = get_db()

            with db:
                db.execute(
                    "UPDATE sessions SET expires_at = 0 WHERE token_hash = ?",
                    (token_hash(sid3),),
                )

        check("expired session rejected", c.get("/").status_code == 302)

        report("DEF-06", start)

        # DEF-07: Input validation

        start = checks
        before = snapshot(app)

        invalid_notes = [
            {"title": "", "content": "Text"},
            {"title": "a" * 121, "content": "Text"},
            {"title": "Test", "content": "   "},
            {"title": "Test", "content": "a" * 10001},
        ]

        for data in invalid_notes:
            check(
                "invalid note rejected", post(a, "/notes/new", data).status_code == 200
            )

        check("invalid notes preserve data", snapshot(app) == before)

        check(
            "oversized request rejected",
            post(
                a, "/notes/new", {"title": "Test", "content": "a" * (256 * 1024)}
            ).status_code
            == 413,
        )

        check("zero ID rejected", a.get("/notes/0").status_code == 404)

        check(
            "large ID rejected", a.get("/notes/9223372036854775808").status_code == 404
        )

        anon = app.test_client()
        n = ids(app, "users")

        for payload in [
            {"username": "ab", "password": "TrainingPass1!"},
            {"username": "invalid_pass_user", "password": "short"},
            {"username": "has space", "password": "TrainingPass1!"},
        ]:
            check(
                "registration validation",
                post(anon, "/register", payload, form="/register").status_code == 200,
            )

        check("no invalid accounts added", ids(app, "users") == n)

        report("DEF-07", start)

        # DEF-08: Login rate limiting

        start = checks
        rate = app.test_client()

        for _ in range(5):
            check(
                "failed attempt",
                login(
                    rate, {"username": "alice", "password": "WrongPassword123!"}
                ).status_code
                == 200,
            )

        check("sixth attempt blocked", login(rate, A).status_code == 429)
        check("no session created", rate.get("/").status_code == 302)

        unknown = app.test_client()

        for _ in range(5):
            check(
                "unknown failed attempt",
                login(
                    unknown,
                    {"username": "unknown_user", "password": "WrongPassword123!"},
                ).status_code
                == 200,
            )

        check(
            "unknown account blocked",
            login(
                unknown, {"username": "unknown_user", "password": "WrongPassword123!"}
            ).status_code
            == 429,
        )

        with app.app_context():
            db = get_db()

            with db:
                db.execute(
                    "UPDATE login_attempts SET window_start = 0 WHERE username = ?",
                    ("alice",),
                )

        check("access restored", login(rate, A).status_code == 302)

        report("DEF-08", start)

        # DEF-10: CSRF protection

        start = checks
        anon = app.test_client()
        n = ids(app, "users")

        check(
            "register missing CSRF",
            anon.post(
                "/register", data={"username": "testcsrf", "password": "TrainingPass1!"}
            ).status_code
            == 403,
        )

        check("no account created", ids(app, "users") == n)

        anon_token = token(anon, "/login")

        check(
            "invalid login CSRF",
            anon.post("/login", data={**A, "csrf_token": "invalid"}).status_code == 403,
        )

        check("login denied", anon.get("/").status_code == 302)

        check(
            "valid login",
            anon.post("/login", data={**A, "csrf_token": anon_token}).status_code
            == 302,
        )

        check("new CSRF token", token(anon) != anon_token)

        before = snapshot(app)

        for route, payload in [
            ("/notes/new", {"title": "Denied", "content": "Denied"}),
            ("/notes/2/edit", {"title": "Denied", "content": "Denied"}),
            ("/notes/2/share", {"username": "bob"}),
            ("/notes/2/revoke", {"username": "bob"}),
            ("/notes/2/delete", {}),
            ("/logout", {}),
        ]:
            check(
                "missing CSRF token " + route,
                a.post(route, data=payload).status_code == 403,
            )

        check(
            "wrong session CSRF rejected",
            a.post(
                "/notes/2/edit",
                data={"title": "Denied", "content": "Denied", "csrf_token": token(b)},
            ).status_code
            == 403,
        )

        check("data unchanged", snapshot(app) == before)
        check("session unchanged", a.get("/").status_code == 200)

        check("GET logout denied", a.get("/logout").status_code == 405)

        check("GET delete denied", a.get("/notes/2/delete").status_code == 405)

        report("DEF-10", start)

        # DEF-09: Security audit logging

        start = checks

        check("owner deletes note", post(a, "/notes/2/delete").status_code == 302)

        check("deleted note inaccessible", a.get("/notes/2").status_code == 404)

        # Simulated audit failure in temporary test database.

        with app.app_context():
            db = get_db()

            with db:
                db.execute("""
                    CREATE TRIGGER fail_delete_audit
                    BEFORE INSERT ON audit_log
                    WHEN NEW.operation = 'delete_note'
                    BEGIN
                        SELECT RAISE(ABORT, 'audit unavailable');
                    END
                """)

        before = snapshot(app)
        failure = post(a, "/notes/3/delete")

        check(
            "generic error response",
            failure.status_code == 500 and failure.data == b"Internal Server Error",
        )

        check("audit failure rolled back deletion", snapshot(app) == before)

        with app.app_context():
            db = get_db()

            rows = db.execute("SELECT * FROM audit_log").fetchall()

            pairs = {(r["operation"], r["result"]) for r in rows}

            required = {
                ("login", "success"),
                ("login", "failure"),
                ("login", "rate_limited"),
                ("share_note", "success"),
                ("revoke_access", "success"),
                ("delete_note", "success"),
                ("notes.view_note", "access_denied_or_missing"),
                ("notes.create_note", "csrf_denied"),
                ("notes.delete_note", "error"),
            }

            check("required events logged", required <= pairs)

            check(
                "mandatory fields present",
                all(
                    r["event_time"] and r["level"] and r["operation"] and r["result"]
                    for r in rows
                ),
            )

            check(
                "successful login subject",
                all(
                    r["subject_id"] is not None
                    for r in rows
                    if r["operation"] == "login" and r["result"] == "success"
                ),
            )

            check(
                "failed login claimed username",
                all(
                    r["claimed_username"]
                    for r in rows
                    if r["operation"] == "login" and r["result"] == "failure"
                ),
            )

            body = str([tuple(r) for r in rows])

            forbidden = [
                A["password"],
                B["password"],
                "WrongPassword123!",
                MARKER,
                sid1,
                sid2,
                sid3,
                old_cookie,
                app.secret_key,
                anon_token,
            ]

            check("sensitive values absent", all(v not in body for v in forbidden))

        report("DEF-09", start)

        print(f"TOTAL: {checks} checks passed; no failures")


if __name__ == "__main__":
    main()
