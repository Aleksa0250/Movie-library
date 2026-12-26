"""Movie search, OMDb errors and error pages."""

import requests

from conftest import FakeResponse


def test_guest_can_search_by_keyword(client):
    response = client.get("/search?q=blade")

    assert response.status_code == 200
    assert "1 result for “blade”" in response.text
    assert "/movie/tt0083658" in response.text


def test_guest_can_search_by_exact_title(client):
    response = client.get("/search?q=Batman&mode=title")

    assert "<h1>Batman</h1>" in response.text
    assert "Log in to save" in response.text


def test_guest_can_open_movie_page(client):
    assert "<h1>Blade Runner</h1>" in client.get("/movie/tt0083658").text


def test_saved_movie_is_marked_in_results(ana):
    ana.post("/favorites/add", data={"imdb_id": "tt0083658"})

    assert "badge-saved" in ana.get("/search?q=blade").text


def test_empty_search_shows_message(client):
    response = client.get("/search?q=+", follow_redirects=True)

    assert "Enter a title or keyword to search." in response.text


def test_no_results(client):
    assert "Movie not found!" in client.get("/search?q=zzzz").text
    assert "Movie not found!" in client.get("/search?q=zzzz&mode=title").text


def test_omdb_problems_show_friendly_message(client, monkeypatch):
    wrong_key = FakeResponse({"Response": "False", "Error": "Invalid API key!"}, 401)
    cases = [
        (requests.exceptions.ReadTimeout(), "took too long to respond"),
        (requests.exceptions.ConnectionError(), "Could not connect"),
        (FakeResponse(None), "invalid response"),
        (wrong_key, "not available right now"),
    ]

    for result, message in cases:

        def broken_get(url, params, timeout):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr("omdb.requests.get", broken_get)
        response = client.get("/search?q=blade")

        assert response.status_code == 200
        assert message in response.text


def test_api_key_is_not_logged(client, monkeypatch, caplog):
    def broken_get(url, params, timeout):
        raise requests.exceptions.ConnectionError(f"{url}?apikey={params['apikey']}")

    monkeypatch.setattr("omdb.requests.get", broken_get)
    response = client.get("/search?q=blade")

    assert "ConnectionError" in caplog.text
    assert "test-api-key" not in caplog.text + response.text


def test_unknown_page_returns_404(client):
    response = client.get("/nothing-here")

    assert response.status_code == 404
    assert "Page not found" in response.text
