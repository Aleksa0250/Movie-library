import json

import pytest
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Favorite, User

BLADE_RUNNER = "tt0083658"
BATMAN = "tt0096895"


def add(client, imdb_id=BLADE_RUNNER):
    return client.post(
        "/favorites/add", data={"imdb_id": imdb_id}, follow_redirects=True
    )


def remove(client, imdb_id=BLADE_RUNNER):
    return client.post(
        "/favorites/remove", data={"imdb_id": imdb_id}, follow_redirects=True
    )


def count_favorites(app):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count(Favorite.id)))


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("GET", "/favorites"),
        ("POST", "/favorites/add"),
        ("POST", "/favorites/remove"),
    ],
)
def test_guests_are_sent_to_login(app, client, method, url):
    response = client.open(url, method=method, data={"imdb_id": BLADE_RUNNER})

    assert response.status_code == 302
    assert response.location.startswith("/login")
    assert count_favorites(app) == 0


def test_add_and_remove_favorite(app, ana):
    assert "Saved “Blade Runner” to favorites." in add(ana).text
    assert "Blade Runner" in ana.get("/favorites").text

    assert "Removed “Blade Runner” from favorites." in remove(ana).text
    assert "No favorites yet." in ana.get("/favorites").text
    assert count_favorites(app) == 0


def test_same_movie_is_saved_only_once(app, ana):
    add(ana)
    assert "already in your favorites" in add(ana).text
    assert count_favorites(app) == 1


def test_database_rejects_duplicates(app, ana):
    add(ana)
    with app.app_context():
        user = db.session.scalar(db.select(User))
        db.session.add(Favorite(user_id=user.id, imdb_id=BLADE_RUNNER, title="Copy"))
        with pytest.raises(IntegrityError):
            db.session.commit()


def test_unknown_movie_is_not_saved(app, ana):
    assert "Movie not found!" in add(ana, "tt9999999").text
    assert "not a valid IMDb ID" in add(ana, "abc").text
    assert count_favorites(app) == 0


def test_users_cannot_see_or_remove_each_others_favorites(app, ana, marko):
    add(ana)

    assert "Blade Runner" not in marko.get("/favorites").text
    assert "not in your favorites" in remove(marko).text
    assert "Blade Runner" in ana.get("/favorites").text


def test_two_users_can_save_the_same_movie(app, ana, marko):
    add(ana)
    add(marko)
    remove(marko)

    assert "Blade Runner" in ana.get("/favorites").text
    assert count_favorites(app) == 1


def test_favorites_are_sorted_by_rating(ana):
    add(ana, BATMAN)
    add(ana, BLADE_RUNNER)

    page = ana.get("/favorites").text
    assert page.index("Blade Runner") < page.index("Batman")


def test_import_favorites_from_json(app, ana, tmp_path):
    file = tmp_path / "favorites.json"
    file.write_text(
        json.dumps(
            [{"imdbID": BATMAN, "title": "Batman", "year": "1989", "rating": "7.5"}]
        ),
        encoding="utf-8",
    )
    original = file.read_text(encoding="utf-8")
    command = ["import-favorites", "ana", "--file", str(file)]
    runner = app.test_cli_runner()

    assert "Imported 1 movies" in runner.invoke(args=command).output
    assert "Imported 0 movies" in runner.invoke(args=command).output
    assert "Batman" in ana.get("/favorites").text
    assert file.read_text(encoding="utf-8") == original
