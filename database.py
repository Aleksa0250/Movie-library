"""Database connection and tables (SQLAlchemy Core).

Run `python database.py` to create the tables.
"""

import os

from dotenv import load_dotenv
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    func,
)

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def is_production():
    """Render sets RENDER=true by itself. On other hosts set APP_ENV=production."""
    return os.getenv("RENDER") == "true" or os.getenv("APP_ENV") == "production"


def get_database_url():
    url = os.getenv("DATABASE_URL")

    if not url:
        if is_production():
            raise RuntimeError(
                "DATABASE_URL must be set in production. "
                "Without it, accounts and favorites would be lost on every restart."
            )
        # Local development: a SQLite file in the instance/ folder.
        folder = os.path.join(BASE_DIR, "instance")
        os.makedirs(folder, exist_ok=True)
        return "sqlite:///" + os.path.join(folder, "movie_library.db")

    # Hosting providers give postgres:// or postgresql:// addresses.
    # SQLAlchemy also needs to know which driver to use (psycopg).
    url = url.replace("postgres://", "postgresql://", 1)
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


# pool_pre_ping checks the connection first, because free databases go to sleep.
engine = create_engine(get_database_url(), pool_pre_ping=True)
metadata = MetaData()

users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(30), unique=True, nullable=False),
    Column("email", String(254), unique=True, nullable=False),
    Column("password_hash", String(255), nullable=False),
    Column("created_at", DateTime(timezone=True), default=func.now(), nullable=False),
)

favorites = Table(
    "favorites",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("imdb_id", String(20), nullable=False),
    Column("title", String(500), nullable=False),
    Column("year", String(20)),
    Column("rating", String(10)),
    Column("genre", String(255)),
    Column("poster", Text),
    Column("created_at", DateTime(timezone=True), default=func.now(), nullable=False),
    # The database itself does not allow a user to save the same movie twice.
    UniqueConstraint("user_id", "imdb_id", name="uq_favorites_user_movie"),
)


def create_tables():
    """Create the tables that do not exist yet. Existing data is never touched."""
    metadata.create_all(engine)


if __name__ == "__main__":
    create_tables()
    print("Database tables are ready.")
