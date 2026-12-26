"""Database models."""

from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    favorites = db.relationship(
        "Favorite", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Favorite(db.Model):
    """A movie saved by one user. Movie details are copied from OMDb."""

    __tablename__ = "favorites"
    __table_args__ = (
        # The database itself guarantees that a user cannot save a movie twice.
        db.UniqueConstraint("user_id", "imdb_id", name="uq_favorites_user_movie"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    imdb_id = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    year = db.Column(db.String(20))
    rating = db.Column(db.String(10))
    genre = db.Column(db.String(255))
    poster = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    user = db.relationship("User", back_populates="favorites")

    @property
    def rating_value(self):
        """Rating as a number for sorting. Missing ratings ("N/A") count as 0."""
        try:
            return float(self.rating)
        except (TypeError, ValueError):
            return 0.0
