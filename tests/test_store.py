import pytest

from ingest.store import fingerprint, store_batch, store_rejections_batch
from tests.fakes import FakeConnection, unique_violation

SEISME = {"id": "us7000abcd", "properties": {"mag": 4.6}, "metadata": {"generated": 1766000000000}}


def test_fingerprint_ignore_un_champ_volatil_imbrique():
    autre_appel = {**SEISME, "metadata": {"generated": 1766000099999}}
    exclude = frozenset({"metadata.generated"})
    assert fingerprint(SEISME, exclude)[1] == fingerprint(autre_appel, exclude)[1]


def test_fingerprint_change_si_le_contenu_change():
    revise = {**SEISME, "properties": {"mag": 4.8}}
    assert fingerprint(SEISME)[1] != fingerprint(revise)[1]


def test_le_payload_stocke_reste_complet():
    raw, _ = fingerprint(SEISME, frozenset({"metadata.generated"}))
    assert "generated" in raw


def test_relance_sur_les_memes_donnees_zero_ligne_de_plus():
    conn = FakeConnection(fail_with=[unique_violation(), unique_violation()])
    inserted, duplicates = store_batch(conn, "seismes_raw", [SEISME, {**SEISME, "id": "x"}],
                                       "id", "usgs", "https://exemple", "run-1")
    assert (inserted, duplicates) == (0, 2)
    assert conn.commits == 1


def test_premier_passage_insere_tout():
    conn = FakeConnection()
    assert store_batch(conn, "seismes_raw", [SEISME], "id", "usgs", "u", "run-1") == (1, 0)
    sql, params = conn.executed[0]
    assert "INSERT INTO seismes_raw" in sql and params[2] == "us7000abcd"


def test_une_autre_erreur_oracle_n_est_pas_avalee():
    import oracledb
    from types import SimpleNamespace

    conn = FakeConnection(fail_with=[oracledb.IntegrityError(SimpleNamespace(code=1400))])
    with pytest.raises(oracledb.IntegrityError):
        store_batch(conn, "seismes_raw", [SEISME], "id", "usgs", "u", "run-1")


def test_table_inconnue_refusee():
    with pytest.raises(ValueError):
        store_batch(FakeConnection(), "commandes_raw", [SEISME], "id", "usgs", "u", "run-1")


def test_rejet_garde_sa_raison():
    conn = FakeConnection()
    store_rejections_batch(conn, "seismes_rejets", [({"id": None}, "mag absente")],
                           "id", "usgs", "u", "run-1")
    sql, params = conn.executed[0]
    assert "rejection_reason" in sql
    assert params[2] is None and params[-1] == "mag absente"
