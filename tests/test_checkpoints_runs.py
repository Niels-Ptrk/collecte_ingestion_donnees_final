from datetime import datetime, timezone

import pytest

from ingest.checkpoints import get_checkpoint, set_checkpoint
from ingest.runs import finish_run, new_run_id, start_run
from tests.fakes import FakeConnection

DEBUT = datetime(2026, 12, 10, tzinfo=timezone.utc)


def test_checkpoint_absent():
    assert get_checkpoint(FakeConnection(), "usgs", DEBUT) is None


def test_checkpoint_lu():
    assert get_checkpoint(FakeConnection(rows=[("2001",)]), "usgs", DEBUT) == "2001"


def test_checkpoint_ecrit_puis_commite():
    conn = FakeConnection()
    set_checkpoint(conn, "usgs", DEBUT, "2001")
    sql, params = conn.executed[0]
    assert sql.startswith("MERGE INTO checkpoints")
    assert params == ["usgs", datetime(2026, 12, 10), "2001"]  # UTC sans fuseau
    assert conn.commits == 1


def test_run_id_lisible_et_unique():
    now = datetime(2026, 12, 18, 9, 30, tzinfo=timezone.utc)
    a, b = new_run_id(now), new_run_id(now)
    assert a.startswith("20261218T093000Z-") and a != b


def test_journal_d_un_run():
    conn = FakeConnection()
    start_run(conn, "r1", "usgs", DEBUT, DEBUT)
    finish_run(conn, "r1", "usgs", "succes", lus=10, inseres=8, doublons=1, rejetes=1)
    assert "'en_cours'" in conn.executed[0][0]
    assert conn.executed[1][1][:6] == ["succes", 10, 8, 1, 1, None]


def test_statut_inconnu_refuse():
    with pytest.raises(ValueError):
        finish_run(FakeConnection(), "r1", "usgs", "ok")


def test_date_naive_refusee():
    with pytest.raises(ValueError):
        get_checkpoint(FakeConnection(), "usgs", datetime(2026, 12, 10))


def test_date_convertie_en_utc():
    from datetime import timedelta

    paris = timezone(timedelta(hours=1))
    conn = FakeConnection()
    set_checkpoint(conn, "usgs", datetime(2026, 12, 10, 1, tzinfo=paris), "1")
    assert conn.executed[0][1][1] == datetime(2026, 12, 10, 0, 0)
