"""Movie search (open to everyone) and personal favorites (login required)."""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Favorite
from omdb import OmdbClient, OmdbError

movies_bp = Blueprint("movies", __name__)


def get_omdb():
    return OmdbClient(current_app.config["OMDB_API_KEY"])


def find_favorite(imdb_id):
    """Find a movie in the current user's favorites, never in anyone else's."""
    return db.session.scalar(
        db.select(Favorite).where(
            Favorite.user_id == current_user.id, Favorite.imdb_id == imdb_id
        )
    )


def get_saved_ids():
    """IMDb IDs of all movies the current user has saved."""
    if not current_user.is_authenticated:
        return set()
    query = db.select(Favorite.imdb_id).where(Favorite.user_id == current_user.id)
    return set(db.session.scalars(query))


@movies_bp.app_context_processor
def inject_saved_ids():
    """Make the saved movies available in every template."""
    return {"saved_ids": get_saved_ids()}


@movies_bp.get("/")
def index():
    return render_template("index.html")


@movies_bp.get("/search")
def search():
    query = request.args.get("q", "").strip()
    mode = "title" if request.args.get("mode") == "title" else "keyword"

    if not query:
        flash("Enter a title or keyword to search.", "error")
        return redirect(url_for("movies.index"))

    movies = []
    error = None
    try:
        if mode == "title":
            movie = get_omdb().search_by_title(query)
            return render_template("movie.html", movie=movie)
        movies = get_omdb().search_by_keyword(query)
    except OmdbError as exc:
        error = str(exc)

    return render_template(
        "results.html", query=query, mode=mode, movies=movies, error=error
    )


@movies_bp.get("/movie/<imdb_id>")
def movie_detail(imdb_id):
    try:
        movie = get_omdb().search_by_id(imdb_id)
    except OmdbError as exc:
        flash(str(exc), "error")
        return redirect(url_for("movies.index"))
    return render_template("movie.html", movie=movie)


@movies_bp.get("/favorites")
@login_required
def favorites_page():
    movies = sorted(
        current_user.favorites, key=lambda movie: movie.rating_value, reverse=True
    )
    return render_template("favorites.html", movies=movies)


@movies_bp.post("/favorites/add")
@login_required
def add_favorite():
    imdb_id = request.form.get("imdb_id", "").strip()

    favorite = find_favorite(imdb_id)
    if favorite:
        flash(f"“{favorite.title}” is already in your favorites.", "info")
        return redirect(url_for("movies.movie_detail", imdb_id=imdb_id))

    # Load the details from OMDb instead of trusting data sent by the browser.
    try:
        movie = get_omdb().search_by_id(imdb_id)
    except OmdbError as exc:
        flash(str(exc), "error")
        return redirect(url_for("movies.index"))

    title = movie.get("Title", "Unknown title")
    db.session.add(
        Favorite(
            user_id=current_user.id,
            imdb_id=imdb_id,
            title=title,
            year=movie.get("Year"),
            rating=movie.get("imdbRating"),
            genre=movie.get("Genre"),
            poster=movie.get("Poster"),
        )
    )
    try:
        db.session.commit()
        flash(f"Saved “{title}” to favorites.", "success")
    except IntegrityError:
        # A double click can send the same request twice.
        db.session.rollback()
        flash(f"“{title}” is already in your favorites.", "info")
    return redirect(url_for("movies.movie_detail", imdb_id=imdb_id))


@movies_bp.post("/favorites/remove")
@login_required
def remove_favorite():
    favorite = find_favorite(request.form.get("imdb_id", "").strip())
    if favorite:
        title = favorite.title
        db.session.delete(favorite)
        db.session.commit()
        flash(f"Removed “{title}” from favorites.", "success")
    else:
        flash("That movie is not in your favorites.", "error")
    return redirect(url_for("movies.favorites_page"))
