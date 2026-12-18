"""Journal des runs : une ligne par (run, source) dans staging.runs (séances 1 et 5).

Tout ce qui écrit laisse une trace : qui, quand, combien. Ce journal alimente aussi le monitoring :
monitoring/exporter.py en tire le volume, les erreurs et la latence de chaque connecteur.

Usage dans un connecteur :

    run_id = new_run_id()
    start_run(conn, run_id, "usgs", start, end)
    try:
        ... fetch, store, checkpoint ...
        finish_run(conn, run_id, "usgs", "succes", lus=..., inseres=..., doublons=..., rejetes=...)
    except Exception as exc:
        finish_run(conn, run_id, "usgs", "echec", erreur=str(exc))
        raise
"""

import uuid
from datetime import datetime, timezone

import oracledb

from ingest.checkpoints import utc_naive

STATUTS = {"succes", "echec"}


def new_run_id(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return f"{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}"


def start_run(
    connection: oracledb.Connection,
    run_id: str,
    source: str,
    interval_start: datetime | None = None,
    interval_end: datetime | None = None,
) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO runs (run_id, source, intervalle_debut, intervalle_fin, statut) "
            "VALUES (:1, :2, :3, :4, 'en_cours')",
            [run_id, source,
             utc_naive(interval_start) if interval_start else None,
             utc_naive(interval_end) if interval_end else None],
        )
    connection.commit()


def finish_run(
    connection: oracledb.Connection,
    run_id: str,
    source: str,
    statut: str,
    *,
    lus: int = 0,
    inseres: int = 0,
    doublons: int = 0,
    rejetes: int = 0,
    erreur: str | None = None,
) -> None:
    if statut not in STATUTS:
        raise ValueError(f"statut inconnu : {statut} (attendu : {', '.join(sorted(STATUTS))})")
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE runs SET statut = :1, fin = SYSTIMESTAMP, lus = :2, inseres = :3, "
            "doublons = :4, rejetes = :5, erreur = :6 WHERE run_id = :7 AND source = :8",
            [statut, lus, inseres, doublons, rejetes, (erreur or "")[:2000] or None, run_id, source],
        )
    connection.commit()
