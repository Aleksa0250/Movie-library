import re

import pytest

from conftest import PASSWORD, login, make_app, register
from extensions import db
from models import User


def count_users(app):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count(User.id)))


def test_register_creates_user_and_logs_in(app, client):
    response = register(client, "ana")

    assert "Welcome, ana!" in response.text
    assert "Logout" in response.text
    assert count_users(app) == 1


def test_password_is_stored_as_hash(app, ana):
    with app.app_context():
        user = db.session.scalar(db.select(User))
        assert PASSWORD not in user.password_hash
        assert user.check_password(PASSWORD)
        assert not user.check_password("wrong")


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"username": "ab"}, "Username must be 3 to 30 characters long."),
        ({"username": "ana maria"}, "Use only letters, numbers"),
        ({"email": "not-an-email"}, "Enter a valid email address."),
        ({"password": "short"}, "Password must be 8 to 128 characters long."),
        ({"confirm": "something-else"}, "Passwords do not match."),
    ],
)
def test_register_rejects_invalid_data(app, client, fields, message):
    response = register(client, **fields)

    assert message in response.text
    assert count_users(app) == 0


def test_username_and_email_must_be_unique(app, ana):
    other = app.test_client()

    response = register(other, "ANA", email="new@example.com")
    assert "That username is already taken." in response.text

    response = register(other, "ana2", email="ANA@example.com")
    assert "An account with that email already exists." in response.text

    assert count_users(app) == 1


@pytest.mark.parametrize("identifier", ["ana", "ANA", "ana@example.com"])
def test_login_with_username_or_email(app, ana, identifier):
    client = app.test_client()

    assert login(client, identifier).status_code == 302
    assert client.get("/favorites").status_code == 200


@pytest.mark.parametrize(
    ("identifier", "password"), [("ana", "wrong-password"), ("nobody", PASSWORD)]
)
def test_login_with_wrong_data_shows_same_error(app, ana, identifier, password):
    client = app.test_client()
    response = login(client, identifier, password)

    assert "Wrong username, email or password." in response.text
    assert client.get("/favorites").status_code == 302


def test_logout(ana):
    response = ana.post("/logout", follow_redirects=True)

    assert "You have been logged out." in response.text
    assert ana.get("/favorites").status_code == 302


def test_logout_does_not_accept_get(ana):
    assert ana.get("/logout").status_code == 405


def test_login_returns_to_requested_page(app, ana):
    client = app.test_client()
    assert client.get("/favorites").location == "/login?next=/favorites"
    assert login(client, next_url="/favorites").location == "/favorites"


@pytest.mark.parametrize(
    "next_url",
    ["https://evil.example", "//evil.example", "/\\evil.example", "/\t/evil.example"],
)
def test_login_never_redirects_to_another_site(app, ana, next_url):
    response = login(app.test_client(), next_url=next_url)
    assert response.location == "/"


def test_forms_without_csrf_token_are_rejected():
    app = make_app(WTF_CSRF_ENABLED=True)
    with app.app_context():
        db.create_all()
    client = app.test_client()

    for url in ("/login", "/register", "/logout", "/favorites/add", "/favorites/remove"):
        response = client.post(url, data={"imdb_id": "tt0083658"})
        assert response.status_code == 400, url
        assert "This form has expired" in response.text

    # The same form works when the token from the page is sent along.
    page = client.get("/register").text
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
    response = client.post(
        "/register",
        data={
            "csrf_token": token,
            "username": "ana",
            "email": "ana@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        },
    )
    assert response.status_code == 302
