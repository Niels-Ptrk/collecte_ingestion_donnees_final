"""DAG de vérification : Airflow voit-il notre code et Oracle ? À lancer à la main une fois.

Il ne fait aucun travail métier : il importe ingest.db et ouvre une connexion par compte.
Vert = l'installation est prête pour les vrais DAG (étape 4).
"""

from datetime import datetime

from airflow.sdk import dag, task

COMPTES = ["staging", "integration", "mart"]


@dag(
    dag_id="verifier_installation",
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["installation"],
)
def verifier_installation():
    @task(retries=0)
    def connexion(compte: str) -> str:
        from ingest.db import connect_as

        with connect_as(compte) as conn:
            return f"{compte} : Oracle {conn.version}"

    connexion.expand(compte=COMPTES)


verifier_installation()
