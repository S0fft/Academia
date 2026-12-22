import secrets
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from flask import Flask
from werkzeug.security import check_password_hash

from app import create_app
from database import get_db
from lr4_verify import login, post, snapshot
from security import (
    valid_login_password,
    valid_note_data,
    valid_registration_password,
    valid_username,
)


def main():
    with TemporaryDirectory(prefix="lr5-acceptance-") as directory:
        root = Path(directory)
        app = create_app(
            {
                "TESTING": True,
                "DATABASE_NAME": str(root / "acceptance.sqlite3"),
            }
        )

        password = "AcceptancePass123!"
        owner = app.test_client()
        reader = app.test_client()
        outsider = app.test_client()

        def register(client, name):
            assert (
                post(
                    client,
                    "/register",
                    {"username": name, "password": password},
                    form="/register",
                ).status_code
                == 302
            )
            assert (
                login(client, {"username": name, "password": password}).status_code
                == 302
            )
            assert client.get("/").status_code == 200

        register(owner, "accept_owner")
        register(reader, "accept_reader")
        register(outsider, "accept_outsider")

        for title in ("Acceptance private", "Acceptance shared"):
            assert (
                post(
                    owner,
                    "/notes/new",
                    {"title": title, "content": "Acceptance content"},
                ).status_code
                == 302
            )

        with app.app_context():
            db = get_db()
            private_id = db.execute(
                "SELECT id FROM notes WHERE title = ?", ("Acceptance private",)
            ).fetchone()[0]
            shared_id = db.execute(
                "SELECT id FROM notes WHERE title = ?", ("Acceptance shared",)
            ).fetchone()[0]

        private_path = f"/notes/{private_id}"
        shared_path = f"/notes/{shared_id}"
        assert (
            post(
                owner, f"{shared_path}/share", {"username": "accept_reader"}
            ).status_code
            == 302
        )

        for path in (private_path, shared_path):
            assert f'href="{path}"'.encode() in owner.get("/").data

        assert f'href="{shared_path}"'.encode() in reader.get("/").data
        assert f'href="{private_path}"'.encode() not in reader.get("/").data
        assert reader.get(shared_path).status_code == 200
        assert outsider.get(shared_path).status_code in (403, 404)
        print("AC-SR-01-02: PASS")

        before = snapshot(app)
        for client in (reader, outsider):
            assert client.get(f"{shared_path}/edit").status_code in (403, 404)
            assert post(
                client,
                f"{shared_path}/edit",
                {"title": "Changed", "content": "Changed"},
            ).status_code in (403, 404)

            for action, data in (
                ("delete", {}),
                ("share", {"username": "accept_outsider"}),
                ("revoke", {"username": "accept_reader"}),
            ):
                assert post(client, f"{shared_path}/{action}", data).status_code in (
                    403,
                    404,
                )

        assert snapshot(app) == before

        assert (
            post(
                owner,
                f"{shared_path}/edit",
                {"title": "Acceptance updated", "content": "Updated content"},
            ).status_code
            == 302
        )

        with app.app_context():
            row = (
                get_db()
                .execute("SELECT title, content FROM notes WHERE id = ?", (shared_id,))
                .fetchone()
            )
            assert tuple(row) == ("Acceptance updated", "Updated content")

        assert (
            post(
                owner,
                "/notes/new",
                {"title": "Acceptance delete", "content": "Temporary content"},
            ).status_code
            == 302
        )

        with app.app_context():
            delete_id = (
                get_db()
                .execute("SELECT id FROM notes WHERE title = ?", ("Acceptance delete",))
                .fetchone()[0]
            )

        assert post(owner, f"/notes/{delete_id}/delete").status_code == 302

        with app.app_context():
            assert (
                get_db()
                .execute("SELECT 1 FROM notes WHERE id = ?", (delete_id,))
                .fetchone()
                is None
            )

        assert owner.get(f"/notes/{delete_id}").status_code in (403, 404)
        print("AC-SR-02-01 / AC-SR-02-02 / AC-SR-03-01: PASS")

        for username, supplied in (
            ("accept_owner", "IncorrectPassword!"),
            ("unknown_lr5", password),
        ):
            client = app.test_client()
            response = login(client, {"username": username, "password": supplied})
            assert response.status_code == 200
            assert "Невірне ім’я користувача або пароль." in response.get_data(
                as_text=True
            )
            assert client.get("/").status_code == 302

        assert owner.get(private_path).status_code == 200
        print("AC-SR-04-01: PASS")

        with app.app_context():
            hashes = [
                row[0]
                for row in get_db().execute(
                    "SELECT password FROM users WHERE username IN (?, ?)",
                    ("accept_owner", "accept_reader"),
                )
            ]
            assert len(hashes) == 2 and hashes[0] != hashes[1]
            assert all(
                h.startswith("scrypt:") and check_password_hash(h, password)
                for h in hashes
            )

        print("AC-SR-05-01: PASS")

        assert app.test_client().get(private_path).status_code == 302
        cookie = owner.get_cookie("session")
        assert cookie is not None

        changed = ("X" if cookie.value[0] != "X" else "Y") + cookie.value[1:]
        client = app.test_client()
        client.set_cookie("session", changed)
        response = client.get(private_path)

        assert response.status_code == 302
        assert b"Acceptance content" not in response.data
        print("AC-SR-06-01: PASS")

        assert all(valid_username("a" * n) for n in (3, 64))
        assert not any(valid_username("a" * n) for n in (0, 2, 65))
        assert all(valid_registration_password("a" * n) for n in (12, 128))
        assert not any(valid_registration_password("a" * n) for n in (0, 11, 129))
        assert all(valid_login_password("a" * n) for n in (1, 128))
        assert not any(valid_login_password("a" * n) for n in (0, 129))
        assert valid_note_data("a" * 120, "b" * 10000)
        assert not valid_note_data("a" * 121, "b")
        assert not valid_note_data("a", "b" * 10001)
        assert not valid_note_data(" ", "b")
        assert not valid_note_data("a", " ")
        print("AC-SR-07-01: PASS")

        instance = root / "startup_check"
        instance.mkdir()
        key_file = instance / "secret.key"

        with patch("app.Flask", partial(Flask, instance_path=str(instance))):
            for value in (None, "invalid"):
                if value is not None:
                    key_file.write_text(value, encoding="ascii")

                try:
                    create_app()
                except RuntimeError as error:
                    assert str(error) == "Missing or invalid secret key"
                else:
                    raise AssertionError("Invalid configuration accepted")

            key = secrets.token_hex(32)
            key_file.write_text(key, encoding="ascii")
            assert create_app().secret_key == key

        print("AC-SR-13-01: PASS")

        before = snapshot(app)

        for action in ("share", "revoke", "delete"):
            assert owner.get(f"{shared_path}/{action}").status_code == 405

        assert owner.get("/logout").status_code == 405
        assert owner.get(private_path).status_code == 200
        assert snapshot(app) == before
        print("AC-SR-14-01: PASS")

        print("TOTAL: 8 supplementary groups passed; no failures")


if __name__ == "__main__":
    main()
