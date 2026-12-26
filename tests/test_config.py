import pytest

from config import load_config, normalize_database_url


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("RENDER", "APP_ENV", "FLASK_SECRET_KEY", "DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)


def test_local_defaults():
    config = load_config()
    assert config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///movie_library.db"
    assert config["SESSION_COOKIE_SECURE"] is False


def test_production_requires_secret_key_and_database(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    with pytest.raises(RuntimeError, match="FLASK_SECRET_KEY"):
        load_config()

    monkeypatch.setenv("FLASK_SECRET_KEY", "secret")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        load_config()

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/name")
    config = load_config()
    assert config["SECRET_KEY"] == "secret"
    assert config["SESSION_COOKIE_SECURE"] is True


@pytest.mark.parametrize("prefix", ["postgres://", "postgresql://"])
def test_postgres_urls_use_psycopg(prefix):
    url = normalize_database_url(prefix + "user:pass@host/name")
    assert url == "postgresql+psycopg://user:pass@host/name"
