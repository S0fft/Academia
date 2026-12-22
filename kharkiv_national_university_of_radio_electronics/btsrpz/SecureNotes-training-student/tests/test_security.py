from html import unescape

import pytest

from conftest import csrf_from, login
from database import get_db
from security import token_hash


PASSWORD = "Lab5TestPass123!"


def make_user(app, username):
    client = app.test_client()
    response = client.post(
        "/register",
        data={
            "username": username,
            "password": PASSWORD,
            "csrf_token": csrf_from(client, "/register"),
        },
    )
    assert response.status_code == 302
    assert login(client, username, PASSWORD).status_code == 200
    assert client.get("/").status_code == 200
    return client


@pytest.fixture
def users(app):
    owner = make_user(app, "owner_lr5")
    reader = make_user(app, "reader_lr5")
    return owner, reader


def post(client, route, data=None, form="/"):
    return client.post(
        route,
        data={**(data or {}), "csrf_token": csrf_from(client, form)},
    )


def create_note(app, owner, title, content):
    response = post(
        owner,
        "/notes/new",
        {"title": title, "content": content},
        form="/notes/new",
    )
    assert response.status_code == 302

    with app.app_context():
        row = (
            get_db()
            .execute(
                "SELECT notes.id FROM notes JOIN users ON users.id = notes.owner_id "
                "WHERE users.username = ? AND notes.title = ?",
                ("owner_lr5", title),
            )
            .fetchone()
        )
        assert row is not None
        return row["id"]


def snapshot(app):
    with app.app_context():
        db = get_db()
        return (
            [tuple(row) for row in db.execute("SELECT * FROM notes ORDER BY id")],
            [
                tuple(row)
                for row in db.execute(
                    "SELECT * FROM note_access ORDER BY note_id, user_id"
                )
            ],
            [
                tuple(row)
                for row in db.execute("SELECT id, username FROM users ORDER BY id")
            ],
        )


def test_st02_private_note_is_hidden(app, users):
    owner, reader = users
    title = "PRIVATE-LR5-TITLE"
    content = "PRIVATE-LR5-CONTENT"
    note_id = create_note(app, owner, title, content)

    response = reader.get(f"/notes/{note_id}")
    assert response.status_code in (403, 404)
    assert content.encode() not in response.data
    assert title.encode() not in response.data

    index = reader.get("/")
    assert index.status_code == 200
    assert f'href="/notes/{note_id}"'.encode() not in index.data
    assert title.encode() not in index.data


def test_st03_reader_cannot_edit_shared_note(app, users):
    owner, reader = users
    note_id = create_note(app, owner, "Shared note", "Original content")
    path = f"/notes/{note_id}"

    assert post(owner, f"{path}/share", {"username": "reader_lr5"}).status_code == 302
    assert reader.get(path).status_code == 200
    before = snapshot(app)

    assert reader.get(f"{path}/edit").status_code in (403, 404)
    response = post(
        reader,
        f"{path}/edit",
        {"title": "Changed title", "content": "Changed content"},
    )
    assert response.status_code in (403, 404)
    assert snapshot(app) == before


def test_st04_revocation_ends_access(app, users):
    owner, reader = users
    note_id = create_note(app, owner, "Revocable note", "Revocable content")
    path = f"/notes/{note_id}"

    assert post(owner, f"{path}/share", {"username": "reader_lr5"}).status_code == 302
    assert reader.get(path).status_code == 200
    assert post(owner, f"{path}/revoke", {"username": "reader_lr5"}).status_code == 302

    response = reader.get(path)
    assert response.status_code in (403, 404)
    assert b"Revocable content" not in response.data
    assert f'href="{path}"'.encode() not in reader.get("/").data

    assert owner.get(path).status_code == 200
    assert post(owner, f"{path}/share", {"username": "reader_lr5"}).status_code == 302
    assert reader.get(path).status_code == 200


def test_st05_logged_out_session_is_rejected(app, users):
    owner, _ = users
    note_id = create_note(app, owner, "Session note", "Session content")
    path = f"/notes/{note_id}"

    assert owner.get(path).status_code == 200
    cookie = owner.get_cookie("session")
    assert cookie is not None

    with owner.session_transaction() as state:
        old_sid = state["sid"]

    assert post(owner, "/logout").status_code == 302

    old_client = app.test_client()
    old_client.set_cookie("session", cookie.value)

    response = old_client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    assert b"Session content" not in response.data

    with app.app_context():
        row = (
            get_db()
            .execute(
                "SELECT 1 FROM sessions WHERE token_hash = ?", (token_hash(old_sid),)
            )
            .fetchone()
        )
        assert row is None


def test_st06_special_characters_are_data(app, users):
    owner, _ = users
    title = "O'Reilly"
    content = "Text with 'quotes', \"quotes\", ; and --."
    before = snapshot(app)

    note_id = create_note(app, owner, title, content)
    after = snapshot(app)
    assert len(after[0]) == len(before[0]) + 1
    assert after[1:] == before[1:]
    assert all(row in after[0] for row in before[0])

    with app.app_context():
        row = (
            get_db()
            .execute("SELECT title, content FROM notes WHERE id = ?", (note_id,))
            .fetchone()
        )
        assert tuple(row) == (title, content)

    response = owner.get(f"/notes/{note_id}")
    assert response.status_code == 200
    assert content in unescape(response.get_data(as_text=True))

    assert owner.get("/notes/not%27a-number").status_code == 404
    assert snapshot(app) == after
