"""Extra commands for the `flask` command line tool."""

import json

import click
from flask.cli import with_appcontext
from sqlalchemy import func

from extensions import db
from models import Favorite, User
from omdb import is_valid_imdb_id


@click.command("import-favorites")
@click.argument("username")
@click.option(
    "--file",
    "file_path",
    default="favorite_movies.json",
    show_default=True,
    type=click.Path(exists=True, dir_okay=False),
)
@with_appcontext
def import_favorites(username, file_path):
    """Copy favorites from the old JSON file into USERNAME's account.

    The JSON file is only read, never changed. Running this twice is safe.
    """
    user = db.session.scalar(
        db.select(User).where(func.lower(User.username) == username.lower())
    )
    if not user:
        raise click.ClickException(f"User '{username}' does not exist. Register first.")

    try:
        with open(file_path, encoding="utf-8") as file:
            movies = json.load(file)
    except ValueError:
        raise click.ClickException(f"{file_path} is not a valid JSON file.") from None

    saved_ids = {favorite.imdb_id for favorite in user.favorites}
    imported = 0
    for movie in movies:
        imdb_id = movie.get("imdbID")
        if not is_valid_imdb_id(imdb_id) or imdb_id in saved_ids:
            continue
        user.favorites.append(
            Favorite(
                imdb_id=imdb_id,
                title=movie.get("title") or "Unknown title",
                year=movie.get("year"),
                rating=movie.get("rating"),
                genre=movie.get("genre"),
                poster=movie.get("poster"),
            )
        )
        saved_ids.add(imdb_id)
        imported += 1

    db.session.commit()
    click.echo(f"Imported {imported} movies, skipped {len(movies) - imported}.")
