"""Shared test setup. Tests use a database in memory and never call OMDb."""

import os

# These must be set BEFORE the app is imported, so tests never touch real data.
os.environ["DATABASE_URL"] = "sqlite://"  # database in memory
os.environ["FLASK_SECRET_KEY"] = "test-secret"
os.environ["OMDB_API_KEY"] = "test-api-key"
os.environ.pop("RENDER", None)
os.environ.pop("APP_ENV", None)

import pytest
import requests

from app import app
from database import engine, metadata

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

NOT_FOUND = {"Response": "False", "Error": "Movie not found!"}


class FakeResponse:
    """Looks like the object that requests.get() returns."""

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
    if "i" in params:
        return FakeResponse(MOVIES.get(params["i"], NOT_FOUND))

    if "t" in params:
        for movie in MOVIES.values():
            if movie["Title"].lower() == params["t"].lower():
                return FakeResponse(movie)
        return FakeResponse(NOT_FOUND)

    found = []
    for movie in MOVIES.values():
        if params["s"].lower() in movie["Title"].lower():
            found.append(movie)
    if found:
        return FakeResponse({"Response": "True", "Search": found})
    return FakeResponse(NOT_FOUND)


@pytest.fixture(autouse=True)
def fresh_app(monkeypatch):
    """Runs for every test: empty tables, fake OMDb and CSRF turned off."""
    metadata.create_all(engine)
    monkeypatch.setattr("omdb.requests.get", fake_omdb_get)
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", False)
    yield
    metadata.drop_all(engine)  # only the in-memory database


@pytest.fixture
def client():
    """A test browser for a guest."""
    return app.test_client()


def register(client, username="ana", email=None, password=PASSWORD, confirm=None):
    if email is None:
        email = f"{username}@example.com"
    if confirm is None:
        confirm = password

    data = {
        "username": username,
        "email": email,
        "password": password,
        "confirm_password": confirm,
    }
    return client.post("/register", data=data, follow_redirects=True)


def login(client, identifier="ana", password=PASSWORD, next_url=None):
    url = "/login"
    if next_url:
        url = "/login?next=" + next_url
    return client.post(url, data={"identifier": identifier, "password": password})


@pytest.fixture
def ana():
    """A browser where the user "ana" is registered and logged in."""
    client = app.test_client()
    register(client, "ana")
    return client


@pytest.fixture
def marko():
    """A second, separate browser with the user "marko" logged in."""
    client = app.test_client()
    register(client, "marko")
    return client
