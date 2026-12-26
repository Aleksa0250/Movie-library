import os

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from auth import auth_bp
from main import API_KEY, MovieLibrary

app = Flask(__name__)
# Signs the session cookie. Set FLASK_SECRET_KEY in .env to keep it stable
# between restarts; otherwise a random one is generated on each start.
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(24).hex()

# The session cookie is not sent with forms from other websites,
# and on Render it is sent only over HTTPS.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("RENDER") == "true"

# Every POST form must contain a valid csrf_token.
CSRFProtect(app)

app.register_blueprint(auth_bp)

library = MovieLibrary(API_KEY)


def rating_value(movie):
    try:
        return float(movie.get("rating"))
    except (TypeError, ValueError):
        return 0.0


@app.context_processor
def inject_globals():
    saved_ids = []
    if "user_id" in session:
        for favorite in library.load_favorites(session["user_id"]):
            saved_ids.append(favorite["imdb_id"])
    return {"favorites_count": len(saved_ids), "saved_ids": saved_ids}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/search")
def search():
    query = request.args.get("q", "").strip()
    mode = request.args.get("mode", "keyword")

    if not query:
        flash("Enter a title or keyword to search.", "error")
        return redirect(url_for("index"))

    if mode == "title":
        movie = library.search_by_title(query)
        if movie:
            return render_template("movie.html", movie=movie)
        return render_template(
            "results.html", query=query, mode=mode, movies=[], error=library.last_error
        )

    movies = library.search_by_keyword(query)
    return render_template(
        "results.html", query=query, mode="keyword", movies=movies, error=library.last_error
    )


@app.get("/movie/<imdb_id>")
def movie_detail(imdb_id):
    movie = library.search_by_id(imdb_id)
    if not movie:
        flash(library.last_error or "Movie not found.", "error")
        return redirect(url_for("index"))
    return render_template("movie.html", movie=movie)


@app.get("/favorites")
def favorites_page():
    if "user_id" not in session:
        flash("Log in to use your favorites.", "info")
        return redirect(url_for("auth.login"))

    movies = library.load_favorites(session["user_id"])
    movies = sorted(movies, key=rating_value, reverse=True)
    return render_template("favorites.html", movies=movies)


@app.post("/favorites/add")
def add_favorite():
    if "user_id" not in session:
        flash("Log in to use your favorites.", "info")
        return redirect(url_for("auth.login"))

    imdb_id = request.form.get("imdb_id", "").strip()
    movie = library.search_by_id(imdb_id)
    if not movie:
        flash(library.last_error or "Movie not found.", "error")
        return redirect(url_for("index"))

    if library.add_to_favorites(session["user_id"], movie):
        flash(f"Saved “{movie.get('Title')}” to favorites.", "success")
    else:
        flash(f"“{movie.get('Title')}” is already in your favorites.", "info")
    return redirect(url_for("movie_detail", imdb_id=imdb_id))


@app.post("/favorites/remove")
def remove_favorite():
    if "user_id" not in session:
        flash("Log in to use your favorites.", "info")
        return redirect(url_for("auth.login"))

    imdb_id = request.form.get("imdb_id", "").strip()
    removed = library.remove_by_id(session["user_id"], imdb_id)
    if removed:
        flash(f"Removed “{removed['title']}” from favorites.", "success")
    else:
        flash("That movie is not in your favorites.", "error")
    return redirect(url_for("favorites_page"))


@app.errorhandler(CSRFError)
def csrf_error(error):
    return render_template(
        "error.html",
        title="This form has expired",
        message="Go back, refresh the page and try again.",
    ), 400


@app.errorhandler(404)
def not_found(error):
    return render_template(
        "error.html",
        title="Page not found",
        message="The address may be mistyped, or the page no longer exists.",
    ), 404


if __name__ == "__main__":
    app.run(debug=True)
