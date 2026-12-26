"""Movie search (open to everyone) and personal favorites (login required)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError

import omdb
from auth import get_current_user, redirect_to_login
from database import engine, favorites

movies_bp = Blueprint("movies", __name__)


# ---------- Database helpers ----------
# Every query filters by user_id, so users only reach their own favorites.


def find_favorite(user_id, imdb_id):
    query = select(favorites).where(
        favorites.c.user_id == user_id,
        favorites.c.imdb_id == imdb_id,
    )
    with engine.begin() as conn:
        return conn.execute(query).mappings().first()


def get_favorites(user_id):
    query = select(favorites).where(favorites.c.user_id == user_id)
    with engine.begin() as conn:
        return conn.execute(query).mappings().all()


def get_rating(movie):
    """Rating as a number, used for sorting. Missing ratings ("N/A") count as 0."""
    try:
        return float(movie["rating"])
    except (TypeError, ValueError):
        return 0.0


# ---------- Routes ----------


@movies_bp.route("/")
def index():
    return render_template("index.html")


@movies_bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    mode = request.args.get("mode", "keyword")
    if mode != "title":
        mode = "keyword"

    if not query:
        flash("Enter a title or keyword to search.", "error")
        return redirect(url_for("movies.index"))

    movies = []

    if mode == "title":
        movie, error = omdb.search_by_title(query)
        if movie:
            return render_template("movie.html", movie=movie)
    else:
        movies, error = omdb.search_by_keyword(query)

    return render_template(
        "results.html", query=query, mode=mode, movies=movies, error=error
    )


@movies_bp.route("/movie/<imdb_id>")
def movie_detail(imdb_id):
    movie, error = omdb.search_by_id(imdb_id)
    if error:
        flash(error, "error")
        return redirect(url_for("movies.index"))
    return render_template("movie.html", movie=movie)


@movies_bp.route("/favorites")
def favorites_page():
    user = get_current_user()
    if user is None:
        return redirect_to_login()

    movies = sorted(get_favorites(user["id"]), key=get_rating, reverse=True)
    return render_template("favorites.html", movies=movies)


@movies_bp.route("/favorites/add", methods=["POST"])
def add_favorite():
    user = get_current_user()
    if user is None:
        return redirect_to_login()

    imdb_id = request.form.get("imdb_id", "").strip()

    favorite = find_favorite(user["id"], imdb_id)
    if favorite:
        flash(f"“{favorite['title']}” is already in your favorites.", "info")
        return redirect(url_for("movies.movie_detail", imdb_id=imdb_id))

    # Load the details from OMDb instead of trusting data sent by the browser.
    movie, error = omdb.search_by_id(imdb_id)
    if error:
        flash(error, "error")
        return redirect(url_for("movies.index"))

    title = movie.get("Title", "Unknown title")
    try:
        with engine.begin() as conn:
            conn.execute(
                insert(favorites).values(
                    user_id=user["id"],
                    imdb_id=imdb_id,
                    title=title,
                    year=movie.get("Year"),
                    rating=movie.get("imdbRating"),
                    genre=movie.get("Genre"),
                    poster=movie.get("Poster"),
                )
            )
        flash(f"Saved “{title}” to favorites.", "success")
    except IntegrityError:
        # A double click can send the same request twice.
        flash(f"“{title}” is already in your favorites.", "info")

    return redirect(url_for("movies.movie_detail", imdb_id=imdb_id))


@movies_bp.route("/favorites/remove", methods=["POST"])
def remove_favorite():
    user = get_current_user()
    if user is None:
        return redirect_to_login()

    imdb_id = request.form.get("imdb_id", "").strip()
    favorite = find_favorite(user["id"], imdb_id)

    if favorite:
        with engine.begin() as conn:
            conn.execute(
                delete(favorites).where(
                    favorites.c.user_id == user["id"],
                    favorites.c.imdb_id == imdb_id,
                )
            )
        flash(f"Removed “{favorite['title']}” from favorites.", "success")
    else:
        flash("That movie is not in your favorites.", "error")

    return redirect(url_for("movies.favorites_page"))
