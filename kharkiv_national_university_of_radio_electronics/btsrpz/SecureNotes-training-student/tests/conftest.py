import re

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    db_file = tmp_path / "test.sqlite3"

    return create_app({"TESTING": True, "DATABASE_NAME": str(db_file)})


@pytest.fixture
def client(app):
    return app.test_client()


def csrf_from(client, path):
    response = client.get(path)

    assert response.status_code == 200

    token = re.search(
        r'name="csrf_token" value="([^"]+)"',
        response.get_data(as_text=True),
    )

    assert token is not None

    return token.group(1)


def login(client, username: str, password: str):
    return client.post(
        "/login",
        data={
            "username": username,
            "password": password,
            "csrf_token": csrf_from(client, "/login"),
        },
        follow_redirects=True,
    )
