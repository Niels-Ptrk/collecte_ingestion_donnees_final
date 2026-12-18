"""Où en est un connecteur, pour reprendre après une panne (séance 2).

Une ligne par (source, début d'intervalle) dans staging.checkpoints. Le curseur est un texte :
un offset de pagination ("2001"), une date, un jeton de page.

Les dates sont stockées en TIMESTAMP UTC sans fuseau : Oracle refuse un TIMESTAMP WITH TIME ZONE
dans une clé primaire (ORA-02329, vu au TP3).

Règle : on écrit le checkpoint APRÈS le commit des données qu'il représente. Un checkpoint un peu
en retard n'est pas grave : l'empreinte et le UNIQUE du staging rattrapent les lignes relues.
"""

from datetime import datetime, timezone

import oracledb


def utc_naive(moment: datetime) -> datetime:
    """Date UTC sans fuseau, comme dans les colonnes TIMESTAMP. Refuse une date naïve en entrée."""
    if moment.tzinfo is None:
        raise ValueError("date sans fuseau : passer une date UTC (tzinfo=timezone.utc)")
    return moment.astimezone(timezone.utc).replace(tzinfo=None)


def get_checkpoint(connection: oracledb.Connection, source: str, interval_start: datetime) -> str | None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT curseur FROM checkpoints WHERE source = :1 AND intervalle_debut = :2",
            [source, utc_naive(interval_start)],
        )
        row = cursor.fetchone()
    return row[0] if row else None


def set_checkpoint(
    connection: oracledb.Connection, source: str, interval_start: datetime, curseur: str
) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "MERGE INTO checkpoints c "
            "USING (SELECT :1 AS source, :2 AS intervalle_debut, :3 AS curseur FROM dual) v "
            "ON (c.source = v.source AND c.intervalle_debut = v.intervalle_debut) "
            "WHEN MATCHED THEN UPDATE SET c.curseur = v.curseur, c.updated_at = SYSTIMESTAMP "
            "WHEN NOT MATCHED THEN INSERT (source, intervalle_debut, curseur) "
            "VALUES (v.source, v.intervalle_debut, v.curseur)",
            [source, utc_naive(interval_start), curseur],
        )
    connection.commit()
