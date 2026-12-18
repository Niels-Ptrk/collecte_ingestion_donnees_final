# Installation, de zéro

Pour chaque membre du groupe, sur sa machine (macOS, Windows ou Linux). Compter 30 minutes la
première fois, surtout pour télécharger les images Docker.

## 1. Les outils

| Outil | Version | Vérifier |
|---|---|---|
| Git | récent | `git --version` |
| Python | **3.12 ou 3.13** (pas 3.14+ : certaines dépendances n'ont pas encore de version) | `python --version` (Windows) ou `python3 --version` |
| Docker Desktop | récent, **6 Go de mémoire** conseillés (Settings > Resources > Memory) | `docker info` |
| GitHub CLI (facultatif) | récent | `gh --version` |
| SQL Developer (facultatif) | récent | pour regarder la base |

Windows : installer Python depuis python.org en cochant « Add python.exe to PATH ». Docker
Desktop demande WSL 2 ; accepter.

## 2. Le dépôt

```bash
git clone https://github.com/Niels-Ptrk/collecte_ingestion_donnees_final.git
cd collecte_ingestion_donnees_final
```

## 3. L'environnement Python

macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Windows (PowerShell) :

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Si PowerShell refuse d'activer : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, puis
relancer la commande.

Vérifier : `python -m pytest` doit afficher `passed`, sans échec.

## 4. Le fichier .env (vos secrets, jamais commités)

```bash
cp .env.example .env        # Windows : copy .env.example .env
```

Ouvrir `.env` et choisir **vos propres** mots de passe : `ORACLE_ADMIN_PWD`, `DB_PWD`,
`INTEGRATION_PWD`, `MART_PWD`, `GRAFANA_ADMIN_PWD`. Lettres et chiffres, au moins 8 caractères,
sans guillemet. Sous macOS/Linux, mettre aussi `AIRFLOW_UID` à la sortie de `id -u`.

Chacun a sa propre base et ses propres mots de passe : on ne les partage pas, ni sur Git ni par
message.

## 5. Oracle et les migrations

```bash
docker compose up -d oracle
docker compose ps            # attendre "healthy" : 2 à 3 minutes au premier démarrage
python scripts/migrate.py    # crée les comptes et les tables
```

Attendu : `9 migration(s) appliquée(s).` Relancé : `Base à jour.`

Si le port 1521 est déjà pris (l'Oracle des TP tourne encore) : l'arrêter
(`docker stop oracle-free`), ou mettre `ORACLE_PORT=1522` et `DB_DSN=localhost:1522/FREEPDB1`
dans `.env`.

## 6. Vérifier que tout est prêt

```bash
python scripts/verifier_installation.py
```

Chaque ligne doit être `OK`. Sinon, la ligne `->` dit quoi faire.

## 7. Airflow (quand on travaille sur le DAG)

```bash
docker compose --profile airflow up -d
```

Ouvrir http://localhost:8080 (airflow / airflow), activer le DAG `verifier_installation` et le
lancer : les trois tâches `connexion` doivent être vertes (staging, integration, mart).

## 8. Prometheus et Grafana (quand on travaille sur le monitoring)

```bash
docker compose --profile monitoring up -d
```

Prometheus : http://localhost:9090 · Grafana : http://localhost:3000 (admin / `GRAFANA_ADMIN_PWD`).

## Arrêter, relancer, repartir de zéro

| Besoin | Commande |
|---|---|
| Arrêter tout (les données restent) | `docker compose --profile "*" stop` |
| Relancer Oracle seul | `docker compose up -d oracle` |
| Effacer la base et tout recommencer | `docker compose --profile "*" down -v`, puis étape 5 |

Avec moins de 6 Go de mémoire pour Docker : ne lancer qu'un profil à la fois en plus d'Oracle, et
ne jamais faire tourner deux bases Oracle en même temps (celle des TP et celle du projet).

## Problèmes connus

| Symptôme | Cause | Solution |
|---|---|---|
| `ORA-12541` / connexion refusée | Oracle pas encore prêt | attendre `healthy` dans `docker compose ps` |
| `ORA-01017` | mot de passe de `.env` différent de celui de la base | `down -v` puis refaire l'étape 5 |
| `Variable … absente` | `.env` incomplet | remplir la variable citée |
| Docker Desktop se ferme | mémoire insuffisante | arrêter les autres conteneurs, monter la mémoire à 6 Go |
| `migrate.py` : « modifiée après avoir été appliquée » | quelqu'un a modifié une migration fusionnée | annuler la modification, écrire une nouvelle migration |
| Diffs où toutes les lignes changent (Windows) | fins de ligne CRLF | `git config --global core.autocrlf input` |
