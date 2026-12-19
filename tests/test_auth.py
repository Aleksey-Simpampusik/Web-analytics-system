from sqlalchemy import func, select

from app.models.users import User
from tests.conftest import login


def test_login_success_sets_cookie(client):
    response = login(client, "admin")

    assert response.status_code == 303
    assert response.headers["location"] == "/analytics_sistem/main_page"
    cookie = response.headers["set-cookie"]
    assert "session=" in cookie
    assert "HttpOnly" in cookie

    page = client.get("/analytics_sistem/main_page")
    assert page.status_code == 200
    assert "Проведение анализа" in page.text
    assert "Загрузка файла" in page.text


def test_login_wrong_password(client):
    response = login(client, "admin", "wrong-password")

    assert response.status_code == 303
    assert response.headers["location"] == "/analytics_sistem/login?error=invalid_credentials"
    assert "session=" not in response.headers.get("set-cookie", "")

    page = client.get(response.headers["location"])
    assert page.status_code == 200
    assert "Неверный логин или пароль" in page.text


def test_guest_redirected_to_login(client):
    response = client.get("/analytics_sistem/orders", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/analytics_sistem/login"


def test_role_permissions(client):
    login(client, "analyst")
    assert client.get("/analytics_sistem/orders").status_code == 200
    assert client.get("/analytics_sistem/orders/new", headers={"accept": "text/html"}).status_code == 403
    assert client.get("/analytics_sistem/upload", headers={"accept": "text/html"}).status_code == 403
    assert client.get("/analytics_sistem/analytics", headers={"accept": "text/html"}).status_code == 403

    login(client, "manager")
    assert client.get("/analytics_sistem/upload", headers={"accept": "text/html"}).status_code == 403
    assert client.get("/analytics_sistem/orders/new", headers={"accept": "text/html"}).status_code == 403


def test_register_creates_only_analyst(client, db_session):
    response = client.post(
        "/analytics_sistem/register",
        data={
            "username": "new_user",
            "password": "secret123",
            "confirm_password": "secret123",
            "role": "admin",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    user = db_session.scalar(select(User).where(User.username == "new_user"))
    assert user is not None
    assert user.role == "analyst"


def test_register_validation_errors(client, db_session):
    mismatch = client.post(
        "/analytics_sistem/register",
        data={"username": "user_one", "password": "secret123", "confirm_password": "other123"},
    )
    duplicate = client.post(
        "/analytics_sistem/register",
        data={"username": "admin", "password": "secret123", "confirm_password": "secret123"},
    )

    assert mismatch.status_code == 400
    assert duplicate.status_code == 400
    assert db_session.scalar(select(func.count()).select_from(User)) == 4
