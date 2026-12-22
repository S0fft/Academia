from conftest import login, csrf_from


def test_login_and_create_note(client):
    response = login(client, "alice", "TrainingPass1!")

    assert response.status_code == 200
    assert "Нотатки" in response.get_data(as_text=True)

    response = client.post(
        "/notes/new",
        data={
            "title": "Моя тестова нотатка",
            "content": "Навчальний текст",
            "csrf_token": csrf_from(client, "/notes/new"),
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Моя тестова нотатка" in response.get_data(as_text=True)


def test_registration_then_login(client):
    response = client.post(
        "/register",
        data={
            "username": "student",
            "password": "StudentPass1!",
            "csrf_token": csrf_from(client, "/register"),
        },
        follow_redirects=True,
    )

    assert "Користувача створено" in response.get_data(as_text=True)

    response = login(client, "student", "StudentPass1!")

    assert response.status_code == 200
