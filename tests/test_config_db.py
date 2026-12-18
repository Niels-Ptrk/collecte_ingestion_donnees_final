import pytest

from ingest import db
from ingest.config import ConfigError, require


def test_variable_absente_message_clair(monkeypatch):
    monkeypatch.delenv("VARIABLE_INEXISTANTE", raising=False)
    with pytest.raises(ConfigError, match="VARIABLE_INEXISTANTE"):
        require("VARIABLE_INEXISTANTE")


def test_schema_inconnu_refuse():
    with pytest.raises(ValueError):
        db.connect_as("system")


def test_chaque_schema_a_son_propre_secret(monkeypatch):
    seen = []
    monkeypatch.setattr(db.oracledb, "connect", seen.append)
    monkeypatch.setenv("DB_DSN", "localhost:1521/FREEPDB1")
    monkeypatch.setenv("INTEGRATION_PWD", "secret-integration")
    db.connect_as("integration")
    assert seen == ["integration/secret-integration@localhost:1521/FREEPDB1"]
