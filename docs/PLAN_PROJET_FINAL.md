# Projet final : plan complet

**Sujet :** Horizon Live, la Terre qui bouge (Menu 4, sujet libre, à faire valider)
**Soutenance :** séance 6, une démo de 10 minutes, sans slides
**Mis à jour :** 18/12/2026

Ce plan reprend, dans l'ordre, ce qu'on a construit pendant les cinq séances : le squelette et le
staging (S1), les connecteurs robustes (S2), la validation, l'intégration et le mart (S3),
l'orchestration Airflow (S4), le monitoring et l'architecture (S5). Chaque règle vue en cours
apparaît ici au moment où elle s'applique, et la checklist finale (section 12) permet de vérifier
qu'aucune n'a été oubliée.

---

## Sommaire

1. Le sujet et les questions
2. Les sources et leurs pièges
3. L'architecture
4. Règles du projet (Git, secrets, données)
5. Étape 1 – Le squelette (séance 1)
6. Étape 2 – Les connecteurs (séance 2)
7. Étape 3 – Vérifier, ranger, répondre (séance 3)
8. Étape 4 – Orchestrer (séance 4)
9. Étape 5 – Surveiller (séance 5)
10. Étape 6 – Expliquer (séance 5)
11. Étape 7 – Répéter la démo
12. Checklist finale avant la soutenance
13. Répartition, branches et calendrier
14. Bonus et options
15. Questions ouvertes
16. Annexe : la demi-page à envoyer pour validation

---

## 1. Le sujet et les questions

Horizon Live est une application qui montre la planète en direct : séismes, tempêtes, feux,
volcans. Pour le cours, on ne construit pas l'application : on construit **le pipeline de données
qui l'alimente**, de bout en bout, des API jusqu'à un mart qui répond à des questions. C'est
exactement la table `events` et le « curseur temporel » de l'étape 3 du plan Horizon Live.

Les questions auxquelles le mart répond (une table par question) :

| # | Question | Table mart | Grain |
|---|---|---|---|
| Q1 | Où et avec quelle force la Terre a-t-elle tremblé, jour par jour ? | `seismes_zone_jour` | un jour × une zone |
| Q2 | Quels événements naturels (feux, tempêtes, volcans) sont actifs, et combien de temps durent-ils ? | `evenements_categorie_semaine` | une semaine × une catégorie |
| Q3 (si le temps le permet) | Quels aéroports ont eu un séisme fort à moins de 150 km ? | `seismes_proches_aeroports` | un jour × un aéroport |

Q1 et Q2 sont le minimum demandé (« au moins deux questions, une table par question »). Q3
croise deux sources, comme la question Vélib' et météo du Menu 1 : c'est celle qui fera la
différence à la soutenance.

### Pourquoi ce sujet coche les cases du Menu 4

| Exigence du sujet libre | Ce qu'on a |
|---|---|
| Au moins deux sources, dont une API | USGS (API), NASA EONET (API), OurAirports (fichier CSV) |
| Sans données personnelles | Séismes, événements naturels, aéroports : aucune personne |
| Des données qui changent dans le temps | USGS révise magnitude et statut après publication ; EONET ferme ses événements plus tard |
| Des défauts réels | Voir section 2 : identifiants qui changent, magnitudes absentes, types qui ne sont pas des séismes… |
| Une clé métier claire | Un séisme = son identifiant USGS ; un événement = son identifiant EONET ; un aéroport = son code `ident` |
| Quelques milliers à quelques millions de lignes | USGS : ~300 à 500 séismes par jour, ~150 000 par an ; EONET : quelques centaines d'événements et quelques milliers de positions par mois ; OurAirports : ~80 000 lignes |

---

## 2. Les sources et leurs pièges

### Les trois sources obligatoires

| Source | Accès | Comment elle expose ses changements | Mode retenu | Clé métier |
|---|---|---|---|---|
| **USGS** (séismes) | API FDSN `earthquake.usgs.gov/fdsnws/event/1/query`, GeoJSON, sans clé | Paramètres `starttime`/`endtime` et `updatedafter` : on peut demander n'importe quel intervalle passé | Batch quotidien, connecteur par intervalle (S4), paginé par `limit`/`offset` (S2) | `id` de l'événement |
| **NASA EONET v3** (feux, tempêtes, volcans) | API `eonet.gsfc.nasa.gov/api/v3/events`, JSON, sans clé | Paramètres `start`/`end`, `status=all` | Batch quotidien, connecteur par intervalle | `id` (`EONET_1234`) ; une position = `id` + `date` |
| **OurAirports** (référentiel) | Fichier `airports.csv` (~80 000 lignes), sans clé | Aucun : seulement l'état courant | Chargement mensuel du fichier entier ; l'empreinte évite les doublons | `ident` |

Le choix suit la grille de la séance 5 : la fraîcheur nécessaire est « le lendemain », la source
a une date interrogeable, donc **batch quotidien par intervalle**. C'est ce qui rend le rejeu et
le backfill possibles (S4).

### Les pièges, et ce qu'on en fait

| Source | Piège | Où on le traite |
|---|---|---|
| USGS | Un séisme est **révisé** après publication (magnitude, statut `automatic` → `reviewed`) | Staging garde chaque version (empreinte différente) ; integration garde la plus récente (`ROW_NUMBER` sur `updated`) |
| USGS | L'**identifiant préféré peut changer** quand un autre réseau devient la référence (champ `ids` = `,us7000abcd,ci40123,`) | ADR n°2 ; règle métier documentée |
| USGS | Des événements qui **ne sont pas des séismes** : `quarry blast`, `explosion`, `ice quake` | Règle métier en integration : Q1 ne compte que `type = 'earthquake'` |
| USGS | Magnitude **absente**, ou **négative** (valide pour les micro-séismes) | Contrat : absente = rejet ; négative = accepté (règle structurelle vs métier, S3) |
| USGS | Plusieurs **échelles** de magnitude (`ml`, `md`, `mb`, `mww`) | Mart : on garde `mag_type` ; la moyenne n'est faite qu'à titre indicatif |
| USGS | `place` en texte libre, parfois vide (« 10 km SW of X, Chile ») | Zone = texte après la dernière virgule, sinon `inconnue` (règle métier écrite) |
| USGS | Dates en **millisecondes depuis 1970**, en UTC | Converties en `TIMESTAMP` UTC en integration (leçon ORA-02329 de S3) |
| USGS | Le champ `metadata.generated` change à chaque appel | Exclu de l'empreinte (comme `generationtime_ms` d'Open-Meteo en S3) |
| EONET | Un événement a **plusieurs positions** (trajectoire d'une tempête) | Deux tables integration : `evenements` et `evenement_positions` |
| EONET | Un événement **se ferme plus tard** (`closed` passe de `null` à une date) | Le MERGE met à jour la ligne existante |
| EONET | Géométries `Polygon` au lieu de `Point`, `magnitudeValue` souvent `null` | Contrat Pydantic : polygone accepté, on garde le centre ; magnitude facultative |
| EONET | Un événement dans **plusieurs catégories** | Catégorie principale = la première ; règle documentée |
| OurAirports | Héliports, bases d'hydravions, aéroports **fermés** | Integration ne garde que `large_airport` et `medium_airport` |
| OurAirports | `iata_code` et `icao_code` souvent vides | Clé métier = `ident`, toujours rempli |
| Toutes | La même réponse relue deux fois | Empreinte SHA-256 + `UNIQUE (source, payload_hash)` (S1) |

---

## 3. L'architecture

```text
                                  ┌──────────────── Airflow (DAG quotidien, S4) ────────────────┐
                                  │  sensor Oracle → connecteurs → validation → staging         │
                                  │  → integration → mart → rapport  (une tâche par responsabilité) │
                                  └───────────────┬─────────────────────────────────────────────┘
                                                  │ lance, ordonne, réessaie, trace
 Sources                     Connecteurs Python   ▼                Oracle Free (FREEPDB1)
 ───────                     ──────────────────────              ───────────────────────────────────────────
 USGS (API)  ──fetch──>  ingest/usgs.py   ──store──>  STAGING   seismes_raw, eonet_raw, aeroports_raw
 EONET (API) ──fetch──>  ingest/eonet.py  ──store──>            *_rejets (DLQ + raison), checkpoints, runs
 OurAirports ──fichier─> ingest/aeroports.py ──────>               │ GRANT SELECT table par table (S3)
                                                                   ▼
                                                     INTEGRATION seismes, evenements, evenement_positions,
                                                                 aeroports  (MERGE, une ligne par clé)
                                                                   │ GRANT SELECT table par table
                                                                   ▼
                                                     MART        seismes_zone_jour, evenements_categorie_semaine,
                                                                 seismes_proches_aeroports + vues v_*
                                                                   │
            ┌──────────────────────────────────────────────────────┼─────────────────────────┐
            ▼                                                      ▼                         ▼
 monitoring/exporter.py ──/metrics──> Prometheus ──> Grafana (4 signaux)        Grafana ou Power BI
 (lit staging.runs et MAX(ingested_at))     │                                   (tableau de bord du mart,
                                            └──> 2 alertes (alerts.yml)          utilisateur mart seul)
```

Le schéma définitif sera redessiné proprement pour la soutenance (étape 6), avec les mêmes boîtes.

Trois comptes Oracle, un par usage, avec le minimum de droits (S1, S5) :

| Compte | Écrit dans | Lit dans | Utilisé par |
|---|---|---|---|
| `staging` | staging | – | les connecteurs |
| `integration` | integration | les tables staging accordées une à une | `transform/run.py` |
| `mart` | mart | les tables integration accordées une à une | `transform/run.py`, le tableau de bord |

---

## 4. Règles du projet

Ces règles viennent du guide « Bonnes pratiques Git » et des cinq séances. Elles s'appliquent dès
le premier commit, et un manquement coûte des points (mot de passe dans l'historique : −5).

### Git

- Le `.gitignore` d'abord : **fait** (PR #1).
- Une branche par étape ou fonctionnalité : `feature/`, `fix/`, `docs/`, `chore/`, `refactor/`, `test/`.
- Jamais de commit direct sur `main`.
- Messages en Conventional Commits : `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`.
- Une PR vers `main` par branche, avec la checklist cochée, relue par un autre membre.
- Fusion avec **« Create a merge commit »** uniquement : jamais squash ni rebase, pour que chacun
  puisse montrer ses commits dans l'historique.
- **On ne modifie jamais une migration déjà appliquée** : on en écrit une nouvelle.

### Secrets

- Aucun mot de passe dans le code ni dans Git. Les mots de passe vont dans `.env` (ignoré) ; on
  versionne un `.env.example` avec les noms des variables, sans valeur.
- Variables : `DB_DSN`, `DB_PWD` (staging), `INTEGRATION_PWD`, `MART_PWD`. Connexion par
  `user/pwd@dsn`.
- Dans Airflow, les secrets passent par les Connections ou l'environnement, jamais par le DAG.
- Contrôle avant chaque PR : `git grep -i -E "password|pwd *=" ` ne doit rien renvoyer de réel.
- Le dépôt est **public** : une fuite ne se rattrape pas en supprimant le fichier.

### Données

- Aucune donnée personnelle dans le pipeline.
- Toute écriture laisse une trace : `run_id`, `source`, `endpoint`, `ingested_at` sur chaque ligne
  de staging, et une ligne par run dans `staging.runs`.

### Dépôts

Le sujet demande les dépôts **m1-db** et **m1-ingestion** du groupe. Organisation proposée
(à confirmer, voir section 15) :

```text
m1-db (migrations)                     m1-ingestion (ce dépôt)
└── migrations/                        ├── ingest/        connecteurs, store, http, validation, metrics
    ├── 000_create_schemas.sql         ├── transform/     run.py + un fichier SQL par table integration/mart
    ├── 001_…                          ├── dags/          pipeline_horizon.py (orchestration seule)
    └── …                              ├── monitoring/    exporter.py, prometheus.yml, alerts.yml, grafana/
                                       ├── tests/
                                       ├── docs/          architecture, adr/, RUNBOOK.md, captures
                                       ├── docker-compose.yml, .env.example, requirements.txt
                                       └── README.md      tout lancer de zéro
```

### Ce qu'on réutilise de nos TP

On ne repart pas de zéro : le code des TP 1 à 4 (dépôt `m1-ingestion-ganpat-patel`) a déjà été
testé sur ces règles.

| Module des TP | Réutilisé pour |
|---|---|
| `ingest/store.py` (`fingerprint`, `store_batch`, `store_rejections_batch`) | Tous les connecteurs |
| `ingest/http.py` (`get_with_retry`) | USGS et EONET, en ajoutant `Retry-After` et le jitter |
| `ingest/pipeline_commandes.py` (étapes du DAG hors du DAG) | `ingest/pipeline_horizon.py` |
| `ingest/alertes.py` (callback d'échec) | Le callback du DAG |
| `transform/run.py` (connexion par schéma, un fichier SQL par étape) | Tel quel |
| `dags/pipeline_commandes.py` (sensor, mapping, branche, retries) | Modèle du nouveau DAG |
| `docker-compose.yml` d'Airflow et ses réglages Airflow 3 | Tel quel, avec les nouveaux montages |

---

## 5. Étape 1 – Le squelette (séance 1)

**Branche :** `feature/squelette-schemas` (m1-db)
**Règle de la séance :** on stocke le brut tel quel ; le script d'ingestion ne crée jamais de
table ; **avant la première ligne de Python, la base refuse déjà ce qui ne doit pas entrer**.

### Migrations

| N° | Fichier | Connecté en | Contenu |
|---|---|---|---|
| 000 | `create_schemas.sql` | admin | Les trois utilisateurs `staging`, `integration`, `mart`, leurs quotas et droits minimum ; mots de passe **lus depuis des variables de substitution SQL\*Plus** (`&staging_pwd`), jamais écrits en clair |
| 001 | `staging_checkpoints.sql` | staging | `checkpoints (source, intervalle_debut, dernier_offset, updated_at, PK(source, intervalle_debut))` |
| 002 | `staging_runs.sql` | staging | `runs (run_id, source, debut, fin, statut, lus, inseres, doublons, rejetes, duree_s, erreur)` : le journal qui alimente le monitoring |
| 003 | `staging_seismes_raw.sql` | staging | Modèle ci-dessous |
| 004 | `staging_seismes_rejets.sql` | staging | Même forme + `rejection_reason VARCHAR2(2000) NOT NULL` |
| 005 | `staging_eonet_raw.sql` | staging | Modèle ci-dessous |
| 006 | `staging_eonet_rejets.sql` | staging | Idem |
| 007 | `staging_aeroports_raw.sql` | staging | Une ligne par aéroport du CSV, en JSON |

Modèle d'une table de staging (celle de la séance 1, plus l'identifiant externe et des CHECK) :

```sql
CREATE TABLE seismes_raw (
    id            NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source        VARCHAR2(100) NOT NULL,                 -- 'usgs'
    endpoint      VARCHAR2(500) NOT NULL,                 -- l'URL appelée
    external_id   VARCHAR2(100) NOT NULL,                 -- l'id USGS, pour lire sans ouvrir le JSON
    ingested_at   TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    run_id        VARCHAR2(100) NOT NULL,
    payload       JSON          NOT NULL,                 -- un séisme, tel que l'API l'a renvoyé
    payload_hash  VARCHAR2(64)  NOT NULL,
    CONSTRAINT ck_seismes_raw_hash CHECK (REGEXP_LIKE(payload_hash, '^[0-9a-f]{64}$')),
    CONSTRAINT uq_seismes_raw UNIQUE (source, payload_hash)
);
```

Décision de grain : **une ligne par séisme** (et non une ligne par réponse de l'API). Une réponse
USGS contient des centaines de séismes ; en les séparant, une révision d'un seul séisme ne
crée qu'une ligne de plus.

### Terminé quand

- Les migrations s'appliquent de zéro, dans l'ordre, sur une base vide.
- Une démonstration SQL montre les refus, **sans Python** : insérer deux fois le même
  `payload_hash` → `ORA-00001` ; un `payload` qui n'est pas du JSON → refus ; un hash mal formé →
  violation du CHECK.
- README de m1-db : tableau des migrations, schéma de connexion, commandes `sqlplus`.

---

## 6. Étape 2 – Les connecteurs (séance 2)

**Branches :** `feature/connecteur-usgs`, `feature/connecteur-eonet`, `feature/referentiel-aeroports`
**Règle de la séance :** un connecteur = trois responsabilités séparées, chacune testée seule :
**fetch**, **store**, **checkpoint**.

### Ce que fait chaque connecteur

| Exigence | USGS | EONET | OurAirports |
|---|---|---|---|
| Lire un intervalle `[start, end)` | `starttime`/`endtime` en UTC ; refus d'un intervalle naïf ou vide | `start`/`end`, `status=all` | sans objet (fichier entier) |
| Paginer | `limit=1000`, `offset` à partir de 1, jusqu'à une page incomplète ; contrôle avec l'endpoint `count` | `limit`, puis découpage de l'intervalle par jour si la limite est atteinte | lecture du CSV par lots de 1 000 |
| Réessayer ce qui est passager | 429, 5xx, timeout réseau : backoff exponentiel `1, 2, 4, 8 s` + jitter, 5 essais au plus ; `Retry-After` écouté en priorité | idem | idem pour le téléchargement |
| Ne pas réessayer le reste | 400, 401, 404, erreur de parsing → échec immédiat avec le message | idem | idem |
| Noter où il en est | après chaque page **commitée**, `checkpoints` reçoit l'offset atteint ; une reprise repart de là | idem, par jour | sans objet |
| Timeout | `connect_timeout` et `read_timeout` sur chaque appel (leçon de la panne PostgreSQL du TP4) | idem | idem |
| Empreinte | SHA-256 du séisme **sans** `metadata.generated` | SHA-256 de l'événement | SHA-256 de la ligne CSV |

L'ordre est toujours le même : **stocker, commiter, puis écrire le checkpoint**. Un checkpoint un
peu en retard n'est pas grave : l'empreinte et le `UNIQUE` rattrapent les lignes relues.

### Tests (sans réseau ni base)

- Pagination : trois pages simulées, la dernière incomplète → trois appels, toutes les lignes.
- Retry : 429 avec `Retry-After: 2` puis 200 → une attente de 2 s, succès ; 401 → aucun nouvel essai.
- Empreinte : deux réponses qui ne diffèrent que par `metadata.generated` → même empreinte.
- Intervalle : naïf ou vide → erreur.
- Checkpoint : écrit seulement après le commit (ordre vérifié avec un faux `conn`).

### Terminé quand

- Chaque connecteur se lance seul : `python -m ingest.usgs --start 2026-12-10 --end 2026-12-11`.
- **Relancé deux fois sur le même intervalle : zéro ligne de plus**, preuve dans le README
  (sortie `inseres=N` puis `inseres=0 doublons=N`).
- Une coupure simulée au milieu d'un intervalle reprend à la bonne page.

---

## 7. Étape 3 – Vérifier, ranger, répondre (séance 3)

**Branches :** `feature/validation-rejets`, `feature/integration-seismes-eonet`, `feature/mart-questions`

### 7.1 Vérifier : contrat de données et rejets

Règle de la séance : **structurel à l'entrée, métier en aval**. Le test : « si l'usage changeait
demain, cette règle changerait-elle ? » Si oui, c'est une règle métier, elle va en integration.

| Source | Règles structurelles (Pydantic, à l'entrée → table de rejets) | Règles métier (en integration ou mart) |
|---|---|---|
| USGS | `id` non vide ; `time` présent et convertible ; `mag` présent et entre −2 et 10 ; latitude entre −90 et 90, longitude entre −180 et 180 ; profondeur entre −10 et 800 km | Ne compter que `type = 'earthquake'` ; zone tirée de `place` ; « séisme fort » = magnitude ≥ 4,5 |
| EONET | `id` non vide ; au moins une catégorie ; au moins une géométrie avec une date valide ; coordonnées dans les bornes | Catégorie principale = la première ; un événement est « actif » une semaine s'il a une position cette semaine-là ou s'il n'est pas fermé |
| OurAirports | `ident` non vide ; latitude et longitude présentes et dans les bornes | Ne garder que `large_airport` et `medium_airport` |

Chaque rejet va dans `*_rejets` avec sa **raison en clair** (« mag absente ; latitude hors bornes »).
Le flux continue, rien n'est perdu, et le taux de rejet devient un signal (étape 5).
`ingest/quality_report.py` sort par run : lus, insérés, rejetés, taux, et les rejets par champ.

### 7.2 Ranger : staging → integration

Migrations m1-db (suite) :

| N° | Contenu | Connecté en |
|---|---|---|
| 008 | `GRANT SELECT ON seismes_raw TO integration` | staging |
| 009 | `GRANT SELECT ON eonet_raw TO integration` | staging |
| 010 | `GRANT SELECT ON aeroports_raw TO integration` | staging |
| 011 | `integration.seismes` : `seisme_id` UNIQUE, `survenu_at TIMESTAMP` (UTC), `magnitude`, `mag_type`, `type_evenement`, `statut`, `lieu`, `zone`, `latitude`, `longitude`, `profondeur_km`, `revise_at`, `staging_id`, `transformed_at` | integration |
| 012 | `integration.evenements` (`evenement_id` UNIQUE, titre, catégorie, ouvert_at, ferme_at…) et `integration.evenement_positions` (UNIQUE `evenement_id, observe_at`) | integration |
| 013 | `integration.aeroports` (`ident` UNIQUE, nom, type, pays, ville, latitude, longitude) | integration |

La transformation, une par fichier dans `transform/`, sur le modèle du TP3 :

1. `JSON_TABLE` pour typer le JSON (dates lues en `VARCHAR2` puis converties : leçon ORA-40688) ;
2. `ROW_NUMBER() OVER (PARTITION BY clé_métier ORDER BY revise_at DESC, ingested_at DESC, id DESC)`
   pour ne garder que la dernière version ;
3. `MERGE` qui **ne réécrit que ce qui a changé** (`WHERE cible.staging_id <> source.staging_id`) ;
4. le `UNIQUE` sur la clé métier est le filet.

Terminé quand : premier lancement `N` lignes, deuxième lancement **0 ligne modifiée** ; une
révision réelle d'un séisme (magnitude changée) donne **1** puis **0**.

### 7.3 Répondre : integration → mart

| N° | Contenu |
|---|---|
| 014 | `GRANT SELECT` sur `seismes`, `evenements`, `evenement_positions`, `aeroports` à `mart`, une table par ligne |
| 015 | `mart.seismes_zone_jour (jour, zone, nb_seismes, magnitude_max, magnitude_moyenne, nb_forts, computed_at, PK(jour, zone))` + vue `v_seismes_zone_jour` aux noms parlants |
| 016 | `mart.evenements_categorie_semaine (semaine, categorie, nb_actifs, nb_nouveaux, nb_clos, duree_moyenne_jours, nb_evenements, computed_at, PK(semaine, categorie))` + vue |
| 017 (Q3) | `mart.seismes_proches_aeroports (jour, aeroport_ident, aeroport_nom, pays, nb_seismes_forts, magnitude_max, distance_min_km, computed_at, PK(jour, aeroport_ident))` + vue ; distance calculée en SQL (formule de haversine) |

Règles reprises du TP3 :

- Une table par question, **au grain de la question**, avec le **nombre de lignes derrière chaque
  moyenne** (`nb_seismes` à côté de `magnitude_moyenne`).
- MERGE incrémental : on met à jour seulement si un chiffre a changé ; une clé qui disparaît
  (séisme reclassé en `quarry blast`) passe à 0 puis est supprimée (`DELETE WHERE nb = 0`).
- Les sommes du mart se vérifient contre integration (requête de contrôle dans le README).

Terminé quand : premier lancement `N`, deuxième **0** ; la chaîne complète relancée donne 0/0/0.

---

## 8. Étape 4 – Orchestrer (séance 4)

**Branches :** `refactor/connecteurs-par-intervalle` (si besoin), `feature/dag-pipeline`,
`feature/dag-fiabilite`, `feature/dag-backfill`
**Règle de la séance :** l'orchestrateur lance, ordonne, réessaie, trace. Il ne fait pas le
travail : **le DAG importe notre code, il ne le contient pas**.

### Le DAG `pipeline_horizon`

```text
oracle_disponible (sensor, reschedule)
        │
     sources  (Variable horizon_config : ["usgs", "eonet"])
        │
 extraire.expand(source)  ──>  valider.expand  ──>  charger_staging
                                                        │
                                              y_a_t_il_des_donnees (branche)
                                    ┌───────────────────┴──────────────────┐
                        transformer_integration                      rien_a_charger
                                    │                                      │
                              construire_mart                              │
                                    └──────────────┬───────────────────────┘
                                                 rapport  (trigger_rule none_failed_min_one_success)
```

Le référentiel aéroports a son propre petit DAG mensuel (`referentiel_aeroports`, `@monthly`).

| Réglage | Valeur | Pourquoi (séance 4) |
|---|---|---|
| `schedule` | `@daily`, `start_date` fixe en UTC, `catchup=False` | Un run = un intervalle d'un jour |
| Intervalle | les tâches lisent `data_interval_start` / `data_interval_end`, **jamais `datetime.now()`** | Rejeu et backfill possibles |
| `max_active_runs` | 1 | Deux runs ne se marchent pas dessus |
| `retries` / `retry_delay` / `retry_exponential_backoff` / `max_retry_delay` | 3 / 30 s / oui / 5 min | Réessayer ce qui est passager |
| `execution_timeout` / `dagrun_timeout` | 10 min / 1 h | Une tâche bloquée ne bloque pas la nuit |
| Sensor | `mode="reschedule"`, `poke_interval=30`, `timeout=600` | Ne pas occuper un slot en attendant Oracle |
| `on_failure_callback` | écrit l'alerte et une ligne `echec` dans `staging.runs` | Alimente le signal « erreurs » |
| XCom | chemins de fichiers et compteurs, **jamais les données** | Règle du cours |
| Test | `tests/test_dag.py` vérifie qu'il n'y a ni SQL ni connexion dans le fichier du DAG | « Sans logique métier dans le DAG » |

Leçons Airflow 3 déjà apprises au TP4, à reprendre dans `docker-compose.yml` et le README :
`AIRFLOW__SCHEDULER__CREATE_CRON_DATA_INTERVALS=true` pour que `@daily` ait un vrai intervalle ;
un déclenchement manuel passe un `logical_date` ; un backfill relancé demande
`--reprocess-behavior completed` ; une Variable d'environnement masque celle de l'interface.

### Terminé quand

- **Run nominal** : un intervalle passe de bout en bout, un chiffre du mart change.
- **Panne et reprise** : la source coupée (ou `simulate_failure=true`) → retries visibles,
  alerte écrite, puis Clear → succès **sur le même intervalle**.
- **Backfill de 7 jours, lancé deux fois** :
  `airflow backfill create --dag-id pipeline_horizon --from-date … --to-date …` ; la première fois
  integration et mart grossissent, la deuxième fois **aucune ligne de plus** (comptages avant/après
  dans le README).
- Captures de la vue Graph : chemin nominal et `rien_a_charger`.

---

## 9. Étape 5 – Surveiller (séance 5)

**Branches :** `feature/monitoring-signaux`, `feature/grafana-alertes`
**Règle de la séance :** un DAG vert ne dit pas que la donnée est arrivée. On regarde **quatre
signaux**, par source, et **la fraîcheur se mesure côté base**.

### Les quatre signaux, pour chaque connecteur

| Signal | Question | Mesure | Métrique Prometheus (label `source`) |
|---|---|---|---|
| Fraîcheur | Depuis quand n'a-t-on rien reçu ? | `SELECT MAX(ingested_at) FROM seismes_raw` (côté base) | `pipeline_last_success_timestamp_seconds` |
| Volume | Combien de lignes, comparé à d'habitude ? | `inseres` par run dans `staging.runs` | `pipeline_rows_ingested_total` |
| Erreurs | Quelle part est rejetée ou échoue ? | `rejetes` par run, runs en échec | `pipeline_rows_rejected_total`, `pipeline_run_failures_total` |
| Latence | Combien de temps ça prend ? | `duree_s` par run | `pipeline_run_duration_seconds` (histogramme) |

Les tâches Airflow sont courtes : elles ne peuvent pas exposer `/metrics` elles-mêmes. Chaque
connecteur écrit donc une ligne dans `staging.runs` à la fin de son run, et un petit service
`monitoring/exporter.py` (toujours allumé, `prometheus_client`) lit cette table et
`MAX(ingested_at)` toutes les 30 s, puis expose `/metrics`. Avantage : la fraîcheur vient de la
base, la seule mesure qui ne peut pas mentir.

Si les ressources de la séance 5 du prof (`monitoring/logs.py`, `metrics.py`, `alerts.yml`) sont
disponibles, on les reprend plutôt que de les réécrire.

Logs structurés : une ligne JSON par événement (`run_id`, `source`, `intervalle`, compteurs,
raison), jamais « Run terminé avec succès ». **Cardinalité** : une métrique par raison de rejet
oui, une par séisme non.

### Le dashboard Grafana

Provisionné depuis le dépôt (`monitoring/grafana/`), une ligne par source, quatre panneaux par
ligne : âge de la dernière donnée, lignes par run, taux de rejet et échecs, durée des runs.
Pas trente graphiques : un dashboard qu'on ne regarde plus ne sert à rien.

### Deux alertes : rares, actionnables, adressées

```yaml
- alert: HorizonSansDonnees
  expr: (time() - pipeline_last_success_timestamp_seconds) > 2 * 86400
  for: 10m
  labels: {severity: page, owner: equipe-data}
  annotations:
    summary: "Aucune donnée {{ $labels.source }} depuis plus de 2 jours"
    runbook: "docs/RUNBOOK.md#pas-de-donnees : vérifier le DAG dans Airflow, puis la source. Relancer avec Clear."

- alert: HorizonTauxDeRejetEleve
  expr: increase(pipeline_rows_rejected_total[1d]) / clamp_min(increase(pipeline_rows_ingested_total[1d]) + increase(pipeline_rows_rejected_total[1d]), 1) > 0.2
  for: 30m
  labels: {severity: warn, owner: equipe-data}
  annotations:
    summary: "Plus de 20 % de rejets sur {{ $labels.source }}"
    runbook: "docs/RUNBOOK.md#rejets : lire la raison dans *_rejets ; si la source a changé de format, corriger le contrat (fix/), puis rejouer l'intervalle."
```

Pas d'alerte sur « un run a duré 10 % de plus » ni de mail à chaque succès (TD 5, exercice 7).

### Terminé quand

- Le dashboard affiche les quatre signaux des deux sources, et bouge après un run.
- Une alerte se déclenche pour de vrai (source coupée ou seuil abaissé pour la démo), avec son
  runbook.

---

## 10. Étape 6 – Expliquer (séance 5)

**Branches :** `docs/architecture-adr`, `docs/runbook`, `docs/readme-de-zero`

### Schéma d'architecture

`docs/architecture.png` (et sa source `.drawio`) : les sources, les trois schémas, Airflow, le
monitoring, le tableau de bord, et les flèches entre eux, comme dans la section 3.

### Trois ADR (une page chacune)

Format du TD 5 : **contexte** (trois lignes), **options** (au moins deux, un avantage et un
inconvénient chacune), **décision** (une phrase), **conséquences** (ce qu'on gagne, ce qu'on
accepte de perdre).

| ADR | Décision | Ce qu'on accepte de perdre |
|---|---|---|
| `docs/adr/001-batch-par-intervalle.md` | Batch quotidien par intervalle pour USGS et EONET, plutôt que streaming ou micro-batch | La fraîcheur : un séisme apparaît dans le mart le lendemain |
| `docs/adr/002-cle-metier-seisme.md` | La clé métier d'un séisme est l'`id` USGS, plutôt qu'une empreinte (heure + position) ou la liste `ids` | Quand USGS change d'id préféré, le même séisme peut apparaître deux fois : risque mesuré et documenté |
| `docs/adr/003-empreinte-un-seisme-par-ligne.md` | En staging, une ligne par séisme avec une empreinte sans champs volatils, plutôt qu'une ligne par réponse d'API | Le lien direct avec la réponse brute d'origine (on garde `endpoint` et `run_id` pour la retrouver) |

### Runbook d'une page : « ça a échoué cette nuit, que faire ? »

`docs/RUNBOOK.md`, sur le modèle de celui du TP4 :

1. Où regarder : Airflow (quelle tâche est rouge), `staging.runs`, les logs JSON, Grafana.
2. Diagnostic par tâche : `oracle_disponible` (Oracle arrêté ?), `extraire` (API en panne, 429,
   format changé ?), `valider` (taux de rejet), `transformer_integration` et `construire_mart`
   (erreur SQL, droits).
3. Comment relancer : Clear sur la tâche, l'aval repart sur le même intervalle ; jamais de
   relance « à la main » sur un autre intervalle.
4. Quand **ne pas** relancer : 401 (clé ou accès), format de source changé (il faut d'abord un
   `fix/` du contrat), disque Oracle plein.
5. Qui prévenir.

### README « de zéro »

Une personne qui clone le dépôt doit tout lancer sans nous :

1. Prérequis : Docker (6 Go de mémoire conseillés), Python 3.12, SQL Developer ou `sqlplus`.
2. `cp .env.example .env`, remplir les mots de passe.
3. Démarrer Oracle, appliquer les migrations de m1-db dans l'ordre.
4. `docker compose up -d` : Airflow, Prometheus, Grafana.
5. Charger le référentiel aéroports, lancer un run, ouvrir le mart.
6. Lancer les tests : `pytest`.
7. Les preuves : sorties des relances (0 ligne), backfill, captures.

---

## 11. Étape 7 – Répéter la démo

**Pas de slides** : Airflow, Grafana, SQL Developer, un terminal. Dix minutes chronométrées,
répétées au moins deux fois en entier.

| Minute | Ce qu'on montre | Où |
|---|---|---|
| 0–1 | La question et le schéma d'architecture | `docs/architecture.png` |
| 1–3 | **Run nominal** : on déclenche le run du jour ; la vue Graph passe au vert | Airflow |
| 3–4 | **Un chiffre du mart qui change** : `nb_seismes` d'une zone avant/après | SQL Developer, `v_seismes_zone_jour` |
| 4–6 | **Une panne et sa reprise** : `simulate_failure=true` (ou API coupée) → retries, alerte ; on remet, Clear → succès sur le même intervalle | Airflow, terminal |
| 6–7 | **Le dashboard** : les quatre signaux ont bougé, l'alerte apparaît puis se résout | Grafana |
| 7–9 | **Backfill relancé deux fois** : 7 jours ; comptages avant/après ; la deuxième fois, aucune ligne de plus | Terminal, SQL Developer |
| 9–10 | Une ADR en une phrase et une question ouverte | `docs/adr/` |

Préparation la veille : Docker démarré et chaud, autres applications fermées, une fenêtre par
outil, requêtes SQL prêtes dans un fichier, un plan B (captures) si le réseau de la salle tombe.

---

## 12. Checklist finale avant la soutenance

**Séance 1 – Squelette**
- [ ] Trois schémas, migrations numérotées, appliquées de zéro sans erreur
- [ ] Staging : `payload JSON`, `payload_hash`, `UNIQUE (source, payload_hash)`, `run_id`, `ingested_at`
- [ ] La base refuse un doublon sans Python (démo `ORA-00001`)
- [ ] Le script d'ingestion ne crée aucune table

**Séance 2 – Connecteurs**
- [ ] Un connecteur par source (au moins deux), fetch / store / checkpoint séparés
- [ ] Pagination, retry sur 429/5xx/timeout avec backoff et jitter, `Retry-After` respecté, pas de retry sur 4xx
- [ ] Checkpoint écrit **après** le commit
- [ ] Relancé deux fois : 0 ligne de plus (preuve dans le README)

**Séance 3 – Vérifier, ranger, répondre**
- [ ] Contrat Pydantic structurel à l'entrée, règles métier en aval
- [ ] Table de rejets par source, avec la raison
- [ ] Une table integration par source, une ligne par clé métier ; relance = 0 ligne modifiée
- [ ] Au moins deux tables mart, une par question, avec vue aux noms parlants et `nb_` derrière chaque moyenne
- [ ] GRANT table par table, par le propriétaire, dans une migration

**Séance 4 – Orchestrer**
- [ ] DAG quotidien, une tâche par responsabilité, aucune logique métier dans le DAG (testé)
- [ ] `data_interval_start` partout, jamais `now()`
- [ ] Retries, backoff, timeouts, callback d'échec, sensor en reschedule
- [ ] Panne → reprise par Clear sur le même intervalle
- [ ] Backfill de 7 jours lancé deux fois sans doublon

**Séance 5 – Surveiller et expliquer**
- [ ] Les quatre signaux par connecteur, fraîcheur mesurée côté base
- [ ] Dashboard Grafana provisionné
- [ ] Deux alertes rares, actionnables, adressées, avec runbook
- [ ] Schéma d'architecture, trois ADR, runbook d'une page, README de zéro

**Git et sécurité**
- [ ] Chaque étape sur sa branche, PR avec checklist, merge commit
- [ ] Chaque membre a ses propres branches et commits visibles
- [ ] Aucune migration appliquée modifiée
- [ ] Aucun mot de passe dans l'historique (`git log -p | grep -i -E "password|pwd"`)

---

## 13. Répartition, branches et calendrier

### Répartition entre les trois membres

Le sujet demande que **chacun puisse montrer ses étapes dans l'historique Git**. Chaque membre
porte donc **une source de bout en bout** (connecteur, contrat, integration, une question du
mart) **et une brique commune**. Les noms sont à remplir ; A, B et C ont une charge équivalente.

| | **Membre A** : ____________ | **Membre B** : ____________ | **Membre C** : ____________ |
|---|---|---|---|
| **Sa source** | USGS (séismes) | NASA EONET (feux, tempêtes, volcans) | OurAirports (référentiel aéroports) |
| **Étape 1 – Squelette** | Migrations communes 000–002 (schémas, `checkpoints`, `runs`) + `seismes_raw` / `seismes_rejets` | `eonet_raw` / `eonet_rejets` | `aeroports_raw` ; structure du dépôt (`requirements.txt`, `.env.example`, `store.py`, `http.py` repris des TP) |
| **Étape 2 – Connecteur** | `ingest/usgs.py` : intervalle, pagination `offset`, retry, checkpoint | `ingest/eonet.py` : intervalle, découpage par jour, retry, checkpoint | `ingest/aeroports.py` : téléchargement du CSV, chargement par lots, empreinte |
| **Étape 3 – Vérifier** | Contrat Pydantic USGS + rejets | Contrat Pydantic EONET + rejets | Contrat OurAirports + `quality_report.py` pour les trois sources |
| **Étape 3 – Ranger** | `integration.seismes` (MERGE, dernière révision) | `integration.evenements` et `evenement_positions` | `integration.aeroports` |
| **Étape 3 – Répondre** | **Q1** `seismes_zone_jour` | **Q2** `evenements_categorie_semaine` | **Q3** `seismes_proches_aeroports` (croise ses aéroports avec les séismes de A) |
| **Brique commune** | — (déjà le squelette commun) | **Étape 4 – Airflow** : DAG, fiabilité, panne et reprise, backfill 7 jours ×2 | **Étape 5 – Monitoring** : `exporter.py`, Prometheus, dashboard Grafana, 2 alertes |
| **Étape 6 – Expliquer** | Schéma d'architecture + ADR 002 (clé métier séisme) | README « de zéro » + ADR 001 (batch par intervalle) | Runbook + ADR 003 (empreinte, un séisme par ligne) |
| **Étape 7 – Démo** | Min. 0–1 et 3–4 : la question, le chiffre du mart qui change | Min. 1–3, 4–6 et 7–9 : run, panne et reprise, backfill | Min. 6–7 et 9–10 : dashboard, alerte, ADR |
| **Relit les PR de** | B | C | A |
| **Bonus / option** | Kafka OpenSky (si tout est fini) | — | Tableau de bord du mart (Power BI ou Grafana) |

Pourquoi ce découpage :

- **Chacun touche aux sept étapes** : à l'oral, n'importe qui peut répondre sur n'importe quelle
  séance, et l'historique Git montre les branches de chacun à chaque étape.
- **A commence le squelette commun** parce que tout le reste en dépend ; pendant ce temps, B prépare
  le `docker-compose.yml` d'Airflow et C la structure du dépôt Python.
- **B et C reçoivent les briques transverses** (Airflow, monitoring) parce que la source de C est un
  simple fichier et celle de B n'a pas de pagination par offset : leur part « source » est plus
  légère que celle de A.
- **Q3 lie C à A** : C a besoin de `integration.seismes` ; il commence par le référentiel et le
  monitoring, puis fait Q3 quand l'integration de A est fusionnée.
- La relecture tourne (A → B → C → A) : chaque PR est relue par quelqu'un qui n'a pas écrit le code.

### Ordre des branches

| Ordre | Branche | Dépôt | Étape | Qui |
|---|---|---|---|---|
| ✅ | `chore/gitignore` | m1-ingestion | 0 | – |
| 1 | `feature/squelette-schemas` | m1-db | 1 | A |
| 2 | `chore/structure-projet` (requirements, `.env.example`, `store.py`, `http.py`, tests) | m1-ingestion | 1–2 | C |
| 3 | `chore/airflow-compose` (compose, réglages Airflow 3, montages) | m1-ingestion | 4 | B |
| 4 | `feature/connecteur-usgs` | les deux | 2 | A |
| 5 | `feature/connecteur-eonet` | les deux | 2 | B |
| 6 | `feature/referentiel-aeroports` | les deux | 2 | C |
| 7 | `feature/validation-usgs` | les deux | 3 | A |
| 8 | `feature/validation-eonet` | les deux | 3 | B |
| 9 | `feature/validation-aeroports-rapport-qualite` | les deux | 3 | C |
| 10 | `feature/integration-seismes` | les deux | 3 | A |
| 11 | `feature/integration-evenements` | les deux | 3 | B |
| 12 | `feature/integration-aeroports` | les deux | 3 | C |
| 13 | `feature/mart-seismes-zone-jour` (Q1) | les deux | 3 | A |
| 14 | `feature/mart-evenements-semaine` (Q2) | les deux | 3 | B |
| 15 | `feature/monitoring-signaux` (`exporter.py`, Prometheus) | m1-ingestion | 5 | C |
| 16 | `feature/dag-pipeline` | m1-ingestion | 4 | B |
| 17 | `feature/dag-fiabilite` | m1-ingestion | 4 | B |
| 18 | `feature/dag-backfill` | m1-ingestion | 4 | B |
| 19 | `feature/grafana-alertes` | m1-ingestion | 5 | C |
| 20 | `feature/mart-seismes-aeroports` (Q3) | les deux | 3 | C |
| 21 | `docs/architecture-adr-002` | m1-ingestion | 6 | A |
| 22 | `docs/readme-de-zero-adr-001` | les deux | 6 | B |
| 23 | `docs/runbook-adr-003` | m1-ingestion | 6 | C |
| 24 | `feature/dashboard-mart` (bonus) | m1-ingestion | bonus | C |
| 25 | `feature/kafka-opensky` (facultatif) | les deux | option | A |

Les branches 1, 2 et 3 démarrent en même temps. Ensuite, chaque membre avance sur sa colonne ; les
seuls points d'attente sont : le DAG (16) attend les connecteurs fusionnés, et Q3 (20) attend
`integration.seismes` (10).

**Règle pour les migrations à trois** : deux personnes ne doivent jamais prendre le même numéro.
Avant d'écrire une migration, on réserve son numéro dans un message au groupe (ou une issue), et on
fusionne dans l'ordre des numéros.

### Calendrier

La date de la séance 6 est à compléter. Découpage conseillé, en pourcentage du temps disponible :

| Phase | Étapes | Part du temps | Point de contrôle |
|---|---|---|---|
| Fondations | 1 et 2 | 30 % | Relance deux fois = 0 ligne, pour USGS et EONET |
| Données utiles | 3 | 25 % | Les deux questions répondent, relance = 0/0/0 |
| Automatisation | 4 | 15 % | Backfill 7 jours deux fois, panne et reprise |
| Surveillance | 5 | 15 % | Dashboard et alerte réelle |
| Explication et démo | 6 et 7 | 15 % | Deux répétitions complètes chronométrées |

Bonus et options seulement quand la checklist de la section 12 est entièrement cochée.

---

## 14. Bonus et options

### Bonus : tableau de bord du mart (Power BI, ou Grafana / Metabase sans Windows)

- Connexion avec l'utilisateur **mart**, et lui seul, en mode Import (ou export CSV du mart).
- Une page, trois à cinq visuels, **un titre-question par visuel**, un filtre de date, le nombre de
  lignes affiché derrière chaque moyenne.
- **Aucun calcul dans l'outil** : s'il manque un chiffre, c'est une table mart de plus.
- À la soutenance : un run du DAG, actualiser, le chiffre bouge.

### Facultatif : une source en continu avec Kafka (avions OpenSky)

À ne faire que si tout le reste est fini, et si la machine le permet. C'est la seule source de
Horizon Live qui justifie le streaming (des positions périmées en quelques secondes).

- Un producteur interroge OpenSky sur une zone (France) toutes les 60 s et publie dans le topic
  `avions`, avec pour **clé** l'`icao24` (même avion, même partition, ordre garanti).
- Un consommateur du groupe `m1-staging` lit par lots, insère en `staging.avions_raw` avec
  empreinte + `UNIQUE`, **commite en base puis commite l'offset** : at-least-once + idempotence.
- Signal propre : le **lag** du consommateur.
- Quota OpenSky : 4 000 crédits par jour ; une zone limitée coûte 1 crédit par appel, donc un appel
  par minute (1 440 crédits) laisse de la marge.
- Volume : quelques centaines d'avions par appel sur la France, soit plusieurs centaines de
  milliers de lignes par jour : prévoir une rétention courte en staging, et ne garder que des
  agrégats en mart.

### Facultatif : archive brute sur MinIO (séance 2)

Une copie des réponses brutes en Parquet, partitionnée par date, jamais écrasée. Utile pour
rejouer sans rappeler l'API.

### Mémoire de la machine

Oracle (~2 Go), Airflow (~1,5 Go), Prometheus et Grafana (~0,3 Go) tiennent dans **6 Go** de
mémoire Docker. Kafka ajoute ~1 Go : à lancer seulement pour sa démo. Au TP4, 3,8 Go n'ont pas
suffi pendant le backfill.

---

## 15. Questions ouvertes

- [ ] **Validation du sujet** : envoyer la demi-page (annexe) au prof et attendre son accord avant
      l'étape 2.
- [ ] **Dépôts** : le sujet parle des dépôts **m1-db** et **m1-ingestion** du groupe. Ce dépôt
      devient-il m1-ingestion, avec un nouveau dépôt m1-db ? Ou un seul dépôt avec deux dossiers,
      si le prof l'accepte ?
- [ ] **Noms des trois membres** dans le tableau de la section 13 (A, B, C).
- [ ] **Date de la séance 6**.
- [ ] Une base Oracle commune ou une par personne ? (Conseil : une par personne, mêmes migrations.)
- [ ] Ressources de la séance 5 du prof (monitoring) disponibles ?

---

## 16. Annexe : la demi-page à envoyer pour validation

> **Projet final – Menu 4 : « Horizon Live, la Terre qui bouge »**
>
> **Question :** où et quand la Terre tremble-t-elle, et quels événements naturels (feux, tempêtes,
> volcans) sont actifs, semaine après semaine ?
>
> **Sources :**
> 1. API USGS (séismes, GeoJSON, sans clé), interrogeable par intervalle de dates, paginée ;
> 2. API NASA EONET v3 (feux, tempêtes, volcans, JSON, sans clé), interrogeable par dates ;
> 3. fichier OurAirports `airports.csv` (référentiel, ~80 000 lignes).
>
> Aucune donnée personnelle.
>
> **Données qui changent et défauts réels :** USGS révise magnitude et statut après publication et
> peut changer l'identifiant préféré d'un séisme ; il mélange séismes, explosions et tirs de
> carrière, avec plusieurs échelles de magnitude et des valeurs absentes. EONET ferme ses
> événements plus tard, a plusieurs positions par événement et des géométries de types différents.
> OurAirports contient héliports et aéroports fermés, et des codes souvent vides.
>
> **Clés métier :** un séisme = son `id` USGS ; un événement = son `id` EONET (une position =
> `id` + date) ; un aéroport = son code `ident`.
>
> **Volume :** environ 300 à 500 séismes par jour (≈150 000 par an), quelques centaines d'événements
> EONET par mois, 80 000 aéroports.
>
> **Tables mart :**
> - `seismes_zone_jour` (jour, zone, nb_seismes, magnitude_max, magnitude_moyenne, nb_forts) ;
> - `evenements_categorie_semaine` (semaine, catégorie, nb_actifs, nb_nouveaux, nb_clos,
>   duree_moyenne_jours) ;
> - si le temps le permet, `seismes_proches_aeroports` (jour, aéroport, nb_seismes_forts,
>   magnitude_max, distance_min_km).
>
> **Mode :** batch quotidien par intervalle (rejouable et backfillable). En option : un flux
> continu d'avions (OpenSky) via Kafka, avec un consommateur idempotent.
