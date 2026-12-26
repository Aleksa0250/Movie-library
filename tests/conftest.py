"""Shared test setup. Tests use an in-memory database and never call OMDb."""

import pytest
import requests

from app import create_app
from extensions import db

PASSWORD = "correct-horse-1"

MOVIES = {
    "tt0083658": {
        "Response": "True",
        "imdbID": "tt0083658",
        "Title": "Blade Runner",
        "Year": "1982",
        "imdbRating": "8.1",
        "Genre": "Action, Drama, Sci-Fi",
        "Poster": "N/A",
        "Type": "movie",
    },
    "tt0096895": {
        "Response": "True",
        "imdbID": "tt0096895",
        "Title": "Batman",
        "Year": "1989",
        "imdbRating": "7.5",
        "Genre": "Action, Adventure",
        "Poster": "N/A",
        "Type": "movie",
    },
}


class FakeResponse:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code
        self.ok = status_code < 400

    def json(self):
        if self.data is None:
            raise requests.exceptions.JSONDecodeError("bad json", "", 0)
        return self.data


def fake_omdb_get(url, params, timeout):
    """Answer like OMDb, using the MOVIES dictionary above."""
    not_found = {"Response": "False", "Error": "Movie not found!"}

    if "i" in params:
        return FakeResponse(MOVIES.get(params["i"], not_found))
    if "t" in params:
        for movie in MOVIES.values():
            if movie["Title"].lower() == params["t"].lower():
                return FakeResponse(movie)
        return FakeResponse(not_found)

    found = [m for m in MOVIES.values() if params["s"].lower() in m["Title"].lower()]
    return FakeResponse({"Response": "True", "Search": found} if found else not_found)


@pytest.fixture(autouse=True)
def fake_omdb(monkeypatch):
    monkeypatch.setattr("omdb.requests.get", fake_omdb_get)


def make_app(**overrides):
    config = {
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "OMDB_API_KEY": "test-api-key",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
    }
    config.update(overrides)
    return create_app(config)


@pytest.fixture
def app():
    app = make_app()
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, username="ana", email=None, password=PASSWORD, confirm=None):
    return client.post(
        "/register",
        data={
            "username": username,
            "email": email or f"{username}@example.com",
            "password": password,
            "confirm_password": password if confirm is None else confirm,
        },
        follow_redirects=True,
    )


def login(client, identifier="ana", password=PASSWORD, next_url=None):
    return client.post(
        "/login",
        query_string={"next": next_url} if next_url else None,
        data={"identifier": identifier, "password": password},
    )


@pytest.fixture
def ana(client):
    """A browser where the user "ana" is registered and logged in."""
    register(client, "ana")
    return client


@pytest.fixture
def marko(app):
    """A second, separate browser with the user "marko" logged in."""
    client = app.test_client()
    register(client, "marko")
    return client
