# Horizon : le pipeline de la Terre qui bouge

Projet final du cours M1 Collecte & ingestion de données (groupe : Ganpat, Darryl, Niels).

Des API publiques (séismes USGS, événements naturels NASA EONET, aéroports OurAirports) jusqu'à
un mart Oracle qui répond à des questions : où et avec quelle force la Terre a-t-elle tremblé,
quels événements naturels sont actifs, quels aéroports ont été proches d'un séisme fort.
Orchestré par Airflow, surveillé par Prometheus et Grafana.

- **Le plan complet et la répartition** : [docs/PLAN_PROJET_FINAL.md](docs/PLAN_PROJET_FINAL.md)
- **Installer sa machine** : [docs/INSTALLATION.md](docs/INSTALLATION.md)
- **Travailler ensemble (Git, PR, migrations, secrets)** : [CONTRIBUTING.md](CONTRIBUTING.md)

## Démarrage rapide

```bash
python3 -m venv .venv && source .venv/bin/activate     # Windows : voir docs/INSTALLATION.md
pip install -r requirements-dev.txt
cp .env.example .env                                    # puis remplir les mots de passe
docker compose up -d oracle                             # attendre "healthy"
python scripts/migrate.py
python scripts/verifier_installation.py
python -m pytest
```

## Organisation du dépôt

```text
db/migrations/     la structure de la base, en fichiers SQL numérotés (scripts/migrate.py les applique)
ingest/            les connecteurs ; briques communes : config, db, http, store, checkpoints, runs
transform/         un fichier SQL par table integration ou mart, lancé par transform/run.py
dags/              les DAG Airflow (orchestration seule, aucune logique métier)
monitoring/        Prometheus, alertes, Grafana (dashboards en JSON)
scripts/           migrate.py, verifier_installation.py
tests/             tests sans réseau ni base, lancés par la CI à chaque PR
docs/              plan, installation, puis architecture, ADR, runbook
```

## Les services

| Service | Démarrage | Adresse |
|---|---|---|
| Oracle Free | `docker compose up -d oracle` | `localhost:1521/FREEPDB1` |
| Airflow | `docker compose --profile airflow up -d` | http://localhost:8080 |
| Prometheus, Grafana | `docker compose --profile monitoring up -d` | http://localhost:9090, http://localhost:3000 |

## Avancement

| Étape | État |
|---|---|
| 0. `.gitignore`, structure, règles de collaboration, CI | fait |
| 1. Squelette : schémas, staging, journal des runs | fait (migrations 000–008) |
| 2. Connecteurs USGS, EONET, OurAirports | à faire |
| 3. Validation, integration, mart | à faire |
| 4. DAG Airflow | installation prête (`verifier_installation`) |
| 5. Monitoring | installation prête (Prometheus, Grafana) |
| 6. Architecture, ADR, runbook | à faire |
| 7. Démo | à faire |
