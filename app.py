"""Application entry point. Gunicorn loads it as `app:app`."""

import os

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import select

from auth import auth_bp, get_current_user
from database import create_tables, engine, favorites, is_production
from movies import movies_bp

load_dotenv()


# ---------- Configuration ----------


def get_secret_key():
    secret_key = os.getenv("FLASK_SECRET_KEY")
    if secret_key:
        return secret_key
    if is_production():
        raise RuntimeError("FLASK_SECRET_KEY must be set in production.")
    # Local development only: everyone is logged out when the server restarts.
    return os.urandom(32).hex()


app = Flask(__name__)
app.config["SECRET_KEY"] = get_secret_key()  # signs the session cookie
app.config["SESSION_COOKIE_HTTPONLY"] = True  # JavaScript cannot read the cookie
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"  # not sent with other sites' forms
app.config["SESSION_COOKIE_SECURE"] = is_production()  # HTTPS only

# Every POST form must contain a valid csrf_token.
csrf = CSRFProtect(app)

app.register_blueprint(movies_bp)
app.register_blueprint(auth_bp)


# ---------- Variables available in every template ----------


@app.context_processor
def inject_user():
    user = get_current_user()
    saved_ids = []

    if user:
        query = select(favorites.c.imdb_id).where(favorites.c.user_id == user["id"])
        with engine.begin() as conn:
            saved_ids = conn.execute(query).scalars().all()

    return {"current_user": user, "saved_ids": saved_ids}


# ---------- Error pages and security headers ----------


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


@app.errorhandler(500)
def server_error(error):
    # A plain static file: templates read the current user from the database,
    # and the database may be the reason for the error.
    return app.send_static_file("500.html"), 500


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"  # no other site can frame us
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


if __name__ == "__main__":
    create_tables()
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
