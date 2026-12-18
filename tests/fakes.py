"""Fausse connexion Oracle pour tester sans base : elle note les requêtes et les commits."""

from types import SimpleNamespace

import oracledb


def unique_violation() -> oracledb.IntegrityError:
    return oracledb.IntegrityError(SimpleNamespace(code=1, message="ORA-00001"))


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=None):
        self.connection.executed.append((sql, params))
        if self.connection.fail_with:
            error = self.connection.fail_with.pop(0)
            if error is not None:
                raise error

    def fetchone(self):
        return self.connection.rows.pop(0) if self.connection.rows else None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeConnection:
    def __init__(self, fail_with=None, rows=None):
        self.executed = []
        self.commits = 0
        self.fail_with = list(fail_with or [])  # une erreur (ou None) par execute, dans l'ordre
        self.rows = list(rows or [])
        self.log = []  # ordre des événements : "execute" / "commit"

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1
        self.log.append("commit")
