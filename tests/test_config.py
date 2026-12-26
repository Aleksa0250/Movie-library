"""Settings that protect the production server."""

import pytest

from app import get_secret_key
from database import get_database_url


def test_local_development_uses_sqlite(monkeypatch):
    monkeypatch.delenv("DATABASE_URL")

    assert get_database_url().startswith("sqlite:///")
    assert get_database_url().endswith("movie_library.db")


def test_production_requires_secret_key_and_database(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("FLASK_SECRET_KEY")
    monkeypatch.delenv("DATABASE_URL")

    with pytest.raises(RuntimeError, match="FLASK_SECRET_KEY"):
        get_secret_key()
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_database_url()


def test_postgres_addresses_use_psycopg(monkeypatch):
    for start in ["postgres://", "postgresql://"]:
        monkeypatch.setenv("DATABASE_URL", start + "user:pass@host/name")

        assert get_database_url() == "postgresql+psycopg://user:pass@host/name"
