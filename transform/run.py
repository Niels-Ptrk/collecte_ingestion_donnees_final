"""Exécute un fichier SQL de transformation avec le compte du schéma qui l'écrit (séance 3).

Lancer :  python -m transform.run integration integration_seismes
          python -m transform.run mart mart_seismes_zone_jour

Un fichier = une instruction (un MERGE). Il est relançable : la deuxième fois, 0 ligne modifiée.
"""

import sys
from pathlib import Path

from ingest.db import connect_as

SCHEMAS = ("integration", "mart")


def read_statement(sql_path: Path) -> str:
    return sql_path.read_text(encoding="utf-8").strip().rstrip(";")


def run_named(schema: str, name: str) -> int:
    """Lance transform/<name>.sql, où que soit le dépôt (machine locale ou conteneur Airflow)."""
    if schema not in SCHEMAS:
        raise ValueError(f"schéma inconnu : {schema} (attendu : {', '.join(SCHEMAS)})")
    path = Path(__file__).parent / f"{name}.sql"
    if not path.is_file():
        raise FileNotFoundError(f"transformation inconnue : {name}")
    with connect_as(schema) as connection, connection.cursor() as cursor:
        cursor.execute(read_statement(path))
        changed = cursor.rowcount
        connection.commit()
    print(f"{schema} <- {path.name} : {changed} ligne(s) insérée(s), mise(s) à jour ou supprimée(s)")
    return changed


if __name__ == "__main__":
    run_named(sys.argv[1], sys.argv[2])
