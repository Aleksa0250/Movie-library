"""Personal favorites and the import from the old JSON file."""

import json

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from database import engine, favorites
from import_favorites import import_favorites

BLADE_RUNNER = "tt0083658"
BATMAN = "tt0096895"


def add(client, imdb_id=BLADE_RUNNER):
    data = {"imdb_id": imdb_id}
    return client.post("/favorites/add", data=data, follow_redirects=True)


def remove(client, imdb_id=BLADE_RUNNER):
    data = {"imdb_id": imdb_id}
    return client.post("/favorites/remove", data=data, follow_redirects=True)


def get_all_favorites():
    with engine.begin() as conn:
        return conn.execute(select(favorites)).mappings().all()


def test_guests_are_sent_to_login(client):
    responses = [
        client.get("/favorites"),
        client.post("/favorites/add", data={"imdb_id": BLADE_RUNNER}),
        client.post("/favorites/remove", data={"imdb_id": BLADE_RUNNER}),
    ]
    for response in responses:
        assert response.status_code == 302
        assert response.location.startswith("/login")

    assert len(get_all_favorites()) == 0


def test_add_and_remove_favorite(ana):
    assert "Saved “Blade Runner” to favorites." in add(ana).text
    assert "Blade Runner" in ana.get("/favorites").text

    assert "Removed “Blade Runner” from favorites." in remove(ana).text
    assert "No favorites yet." in ana.get("/favorites").text
    assert len(get_all_favorites()) == 0


def test_same_movie_is_saved_only_once(ana):
    add(ana)

    assert "already in your favorites" in add(ana).text
    assert len(get_all_favorites()) == 1


def test_database_rejects_duplicates(ana):
    add(ana)
    user_id = get_all_favorites()[0]["user_id"]

    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                insert(favorites).values(
                    user_id=user_id, imdb_id=BLADE_RUNNER, title="Copy"
                )
            )


def test_unknown_movie_is_not_saved(ana):
    assert "Movie not found!" in add(ana, "tt9999999").text
    assert "not a valid IMDb ID" in add(ana, "abc").text
    assert len(get_all_favorites()) == 0


def test_users_cannot_see_or_remove_each_others_favorites(ana, marko):
    add(ana)

    assert "Blade Runner" not in marko.get("/favorites").text
    assert "not in your favorites" in remove(marko).text
    assert "Blade Runner" in ana.get("/favorites").text


def test_two_users_can_save_the_same_movie(ana, marko):
    add(ana)
    add(marko)
    remove(marko)

    assert "Blade Runner" in ana.get("/favorites").text
    assert len(get_all_favorites()) == 1


def test_favorites_are_sorted_by_rating(ana):
    add(ana, BATMAN)
    add(ana, BLADE_RUNNER)

    page = ana.get("/favorites").text
    assert page.index("Blade Runner") < page.index("Batman")


def test_import_favorites_from_json(ana, tmp_path):
    file = tmp_path / "favorites.json"
    movies = [{"imdbID": BATMAN, "title": "Batman", "year": "1989", "rating": "7.5"}]
    file.write_text(json.dumps(movies), encoding="utf-8")
    original = file.read_text(encoding="utf-8")

    assert import_favorites("ANA", file) == (1, 0)
    assert import_favorites("ana", file) == (0, 1)  # nothing is imported twice
    assert "Batman" in ana.get("/favorites").text
    assert file.read_text(encoding="utf-8") == original

    with pytest.raises(ValueError):
        import_favorites("nobody", file)
