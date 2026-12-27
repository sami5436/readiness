from readiness import config


def test_database_url_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://example/other")
    assert config.database_url() == "postgresql://example/other"


def test_squadron_history_covers_at_least_a_year():
    assert (config.AS_OF - config.HISTORY_START).days >= 365
