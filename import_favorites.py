"""Copy favorites from the old JSON file into a user's account.

Usage: python import_favorites.py USERNAME

The JSON file is only read, never changed. Running this twice is safe.
"""

import json
import sys

from sqlalchemy import func, insert, select

from database import create_tables, engine, favorites, users
from omdb import is_valid_imdb_id


def import_favorites(username, file_path="favorite_movies.json"):
    """Return two numbers: how many movies were imported and how many skipped."""
    with open(file_path, encoding="utf-8") as file:
        movies = json.load(file)

    imported = 0
    with engine.begin() as conn:
        user_query = select(users.c.id).where(
            func.lower(users.c.username) == username.lower()
        )
        user_id = conn.execute(user_query).scalar()
        if user_id is None:
            raise ValueError(f"User '{username}' does not exist. Register first.")

        saved_query = select(favorites.c.imdb_id).where(favorites.c.user_id == user_id)
        saved_ids = set(conn.execute(saved_query).scalars())

        for movie in movies:
            imdb_id = movie.get("imdbID")
            if not is_valid_imdb_id(imdb_id) or imdb_id in saved_ids:
                continue

            conn.execute(
                insert(favorites).values(
                    user_id=user_id,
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

    return imported, len(movies) - imported


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python import_favorites.py USERNAME")

    create_tables()
    try:
        imported, skipped = import_favorites(sys.argv[1])
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print(f"Imported {imported} movies, skipped {skipped}.")
