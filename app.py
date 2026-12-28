import os

import requests
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from auth import auth_bp
from main import MovieLibrary

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(24).hex()


app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("RENDER") == "true"


CSRFProtect(app)

app.register_blueprint(auth_bp)

library = MovieLibrary()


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

    movie = None
    movies = []
    error = None

    try:
        if mode == "title":
            movie = library.search_by_title(query)
        else:
            movies = library.search_by_keyword(query)
    except requests.exceptions.Timeout:
        error = "The movie service took too long to respond."
    except requests.exceptions.RequestException:
        error = "Could not connect to the movie service."
    except ValueError as e:
        error = str(e)

    if movie:
        return render_template("movie.html", movie=movie)
    return render_template("results.html", query=query, movies=movies, error=error)


@app.get("/movie/<imdb_id>")
def movie_detail(imdb_id):
    try:
        movie = library.search_by_id(imdb_id)
    except requests.exceptions.Timeout:
        flash("The movie service took too long to respond.", "error")
        return redirect(url_for("index"))
    except requests.exceptions.RequestException:
        flash("Could not connect to the movie service.", "error")
        return redirect(url_for("index"))
    except ValueError as e:
        flash(str(e), "error")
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
    try:
        movie = library.search_by_id(imdb_id)
    except requests.exceptions.Timeout:
        flash("The movie service took too long to respond.", "error")
        return redirect(url_for("index"))
    except requests.exceptions.RequestException:
        flash("Could not connect to the movie service.", "error")
        return redirect(url_for("index"))
    except ValueError as e:
        flash(str(e), "error")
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
