"""Insertion idempotente en staging (séance 1) et rejets avec leur raison (séance 3).

Relancer deux fois sur les mêmes données n'ajoute rien : chaque objet a une empreinte SHA-256,
la table a UNIQUE (source, payload_hash), et un doublon refusé par la base (ORA-00001) est compté,
pas propagé. Les champs volatils (ex. metadata.generated chez USGS) sont exclus de l'empreinte.
"""

import hashlib
import json

import oracledb

# Seules ces tables peuvent recevoir des insertions : une nouvelle table = une ligne ici.
STAGING_TABLES = {"seismes_raw", "eonet_raw", "aeroports_raw"}
REJECT_TABLES = {"seismes_rejets", "eonet_rejets", "aeroports_rejets"}

ORA_UNIQUE_VIOLATION = 1


def fingerprint(item: dict, exclude: frozenset[str] = frozenset()) -> tuple[str, str]:
    """Le JSON complet (stocké tel quel) et l'empreinte du contenu sans les champs volatils.

    Un champ imbriqué s'exclut avec un point : "metadata.generated".
    """
    raw = json.dumps(item, sort_keys=True, ensure_ascii=False)
    return raw, hashlib.sha256(json.dumps(_without(item, exclude), sort_keys=True).encode()).hexdigest()


def _without(item: dict, exclude: frozenset[str]) -> dict:
    result = {}
    for key, value in item.items():
        if key in exclude:
            continue
        nested = frozenset(e.split(".", 1)[1] for e in exclude if e.startswith(f"{key}."))
        result[key] = _without(value, nested) if nested and isinstance(value, dict) else value
    return result


def _insert_all(connection, rows) -> tuple[int, int]:
    inserted = duplicates = 0
    with connection.cursor() as cursor:
        for sql, params in rows:
            try:
                cursor.execute(sql, params)
                inserted += 1
            except oracledb.IntegrityError as exc:
                if exc.args[0].code != ORA_UNIQUE_VIOLATION:
                    raise
                duplicates += 1
    connection.commit()
    return inserted, duplicates


def store_batch(
    connection: oracledb.Connection,
    table: str,
    items: list[dict],
    id_field: str,
    source: str,
    endpoint: str,
    run_id: str,
    hash_exclude: frozenset[str] = frozenset(),
) -> tuple[int, int]:
    """Insère un lot puis commit. Renvoie (insérés, doublons)."""
    if table not in STAGING_TABLES:
        raise ValueError(f"Table de staging inconnue : {table}")
    sql = (
        f"INSERT INTO {table} (source, endpoint, external_id, run_id, payload, payload_hash) "
        "VALUES (:1, :2, :3, :4, :5, :6)"
    )
    rows = []
    for item in items:
        raw, payload_hash = fingerprint(item, hash_exclude)
        rows.append((sql, [source, endpoint, str(item[id_field]), run_id, raw, payload_hash]))
    return _insert_all(connection, rows)


def store_rejections_batch(
    connection: oracledb.Connection,
    table: str,
    items: list[tuple[dict, str]],
    id_field: str,
    source: str,
    endpoint: str,
    run_id: str,
    hash_exclude: frozenset[str] = frozenset(),
) -> tuple[int, int]:
    """Range les objets refusés par le contrat, chacun avec sa raison en clair."""
    if table not in REJECT_TABLES:
        raise ValueError(f"Table de rejets inconnue : {table}")
    sql = (
        f"INSERT INTO {table} "
        "(source, endpoint, external_id, run_id, payload, payload_hash, rejection_reason) "
        "VALUES (:1, :2, :3, :4, :5, :6, :7)"
    )
    rows = []
    for item, reason in items:
        raw, payload_hash = fingerprint(item, hash_exclude)
        identifier = item.get(id_field)
        external_id = str(identifier) if identifier is not None else None
        rows.append((sql, [source, endpoint, external_id, run_id, raw, payload_hash, reason[:2000]]))
    return _insert_all(connection, rows)
