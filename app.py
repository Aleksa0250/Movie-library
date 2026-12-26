"""Application entry point. Gunicorn loads it as `app:app`."""

import os

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from auth import auth_bp
from commands import import_favorites
from config import load_config
from extensions import csrf, db, login_manager, migrate
from movies import movies_bp


def create_app(test_config=None):
    """Create the Flask app. Tests pass their own settings in test_config."""
    app = Flask(__name__)
    app.config.update(test_config if test_config is not None else load_config())

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(movies_bp)
    app.register_blueprint(auth_bp)
    app.cli.add_command(import_favorites)

    register_error_pages(app)
    app.after_request(add_security_headers)
    return app


def register_error_pages(app):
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
        # A plain static file: templates load the current user from the
        # database, and the database may be the reason for the error.
        return app.send_static_file("500.html"), 500


def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
