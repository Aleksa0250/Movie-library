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
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL was not found!")

# pool_pre_ping replaces a connection that the database closed in the meantime.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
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
    # One user cannot save the same movie twice.
    UniqueConstraint("user_id", "imdb_id", name="uq_favorites_user_movie"),
)

# Creates only the tables that do not exist yet. Existing data is not changed.
metadata.create_all(engine)
