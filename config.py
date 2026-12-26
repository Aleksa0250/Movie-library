"""Application settings, read from environment variables (or a local .env file)."""

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DATABASE_URL = "sqlite:///movie_library.db"  # stored in the instance/ folder


def is_production():
    """Render sets RENDER=true automatically. Use APP_ENV=production elsewhere."""
    return os.getenv("RENDER") == "true" or os.getenv("APP_ENV") == "production"


def normalize_database_url(url):
    """Tell SQLAlchemy to use the psycopg 3 driver for PostgreSQL URLs.

    Hosting providers hand out URLs starting with postgres:// or postgresql://.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def load_config():
    """Build the Flask configuration and refuse to start an unsafe production app."""
    production = is_production()
    secret_key = os.getenv("FLASK_SECRET_KEY")
    database_url = os.getenv("DATABASE_URL")

    if production and not secret_key:
        raise RuntimeError("FLASK_SECRET_KEY must be set in production.")
    if production and not database_url:
        raise RuntimeError(
            "DATABASE_URL must be set in production. "
            "Without it, accounts and favorites would be lost on every restart."
        )

    return {
        # The random fallback is for local development only. It logs everyone
        # out whenever the server restarts.
        "SECRET_KEY": secret_key or os.urandom(32).hex(),
        "OMDB_API_KEY": os.getenv("OMDB_API_KEY"),
        "SQLALCHEMY_DATABASE_URI": normalize_database_url(
            database_url or DEFAULT_DATABASE_URL
        ),
        # Free databases go to sleep, so check a connection before using it.
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": production,  # HTTPS only
    }
