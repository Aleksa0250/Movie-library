"""Registration, login, logout, sessions and CSRF."""

import re
from urllib.parse import quote

from sqlalchemy import delete, select
from werkzeug.security import check_password_hash

from app import app
from conftest import PASSWORD, login, register
from database import engine, users


def get_users():
    with engine.begin() as conn:
        return conn.execute(select(users)).mappings().all()


def test_register_creates_user_and_logs_in(client):
    response = register(client, "ana")

    assert "Welcome, ana!" in response.text
    assert "Logout" in response.text
    assert len(get_users()) == 1


def test_password_is_stored_as_hash(ana):
    password_hash = get_users()[0]["password_hash"]

    assert PASSWORD not in password_hash
    assert check_password_hash(password_hash, PASSWORD)


def test_register_rejects_invalid_data(client):
    cases = [
        ({"username": "ab"}, "Username must be 3 to 30 characters long."),
        ({"username": "ana maria"}, "Use only letters, numbers"),
        ({"email": "not-an-email"}, "Enter a valid email address."),
        ({"password": "short"}, "Password must be 8 to 128 characters long."),
        ({"confirm": "something-else"}, "Passwords do not match."),
    ]
    for fields, message in cases:
        response = register(client, **fields)
        assert message in response.text

    assert len(get_users()) == 0


def test_username_and_email_must_be_unique(client, ana):
    response = register(client, "ANA", email="new@example.com")
    assert "That username is already taken." in response.text

    response = register(client, "ana2", email="ANA@example.com")
    assert "An account with that email already exists." in response.text

    assert len(get_users()) == 1


def test_login_with_username_or_email(ana):
    for identifier in ["ana", "ANA", "ana@example.com"]:
        client = app.test_client()

        assert login(client, identifier).status_code == 302
        assert client.get("/favorites").status_code == 200


def test_login_with_wrong_data_shows_same_error(client, ana):
    for identifier, password in [("ana", "wrong-password"), ("nobody", PASSWORD)]:
        response = login(client, identifier, password)

        assert "Wrong username, email or password." in response.text
        assert client.get("/favorites").status_code == 302


def test_login_starts_a_new_session(client, ana):
    with client.session_transaction() as session:
        session["left_over"] = "value from before login"

    login(client)

    with client.session_transaction() as session:
        assert "left_over" not in session
        assert "user_id" in session


def test_logout(ana):
    response = ana.post("/logout", follow_redirects=True)

    assert "You have been logged out." in response.text
    assert ana.get("/favorites").status_code == 302
    assert ana.get("/logout").status_code == 405  # only POST is allowed


def test_session_of_deleted_user_is_ignored(ana):
    with engine.begin() as conn:
        conn.execute(delete(users))

    assert ana.get("/favorites").status_code == 302


def test_login_returns_to_requested_page(client, ana):
    assert client.get("/favorites").location == "/login?next=/favorites"
    assert login(client, next_url="/favorites").location == "/favorites"


def test_login_never_redirects_to_another_site(ana):
    bad_addresses = [
        "https://evil.example",
        "//evil.example",
        "/\\evil.example",
        "/\t/evil.example",
    ]
    for address in bad_addresses:
        response = login(app.test_client(), next_url=quote(address, safe=""))
        assert response.location == "/"


def test_forms_without_csrf_token_are_rejected(client):
    app.config["WTF_CSRF_ENABLED"] = True  # restored by the fresh_app fixture

    urls = ["/login", "/register", "/logout", "/favorites/add", "/favorites/remove"]
    for url in urls:
        response = client.post(url, data={"imdb_id": "tt0083658"})
        assert response.status_code == 400
        assert "This form has expired" in response.text

    # The same form works when the token from the page is sent along.
    page = client.get("/register").text
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    data = {
        "csrf_token": token,
        "username": "ana",
        "email": "ana@example.com",
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }
    assert client.post("/register", data=data).status_code == 302
