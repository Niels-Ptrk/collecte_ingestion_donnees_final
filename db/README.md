# Base de données : les migrations

Toute la structure de la base vit ici, dans des fichiers SQL numérotés. Le code Python ne crée
jamais de table (séance 1).

## Appliquer

```bash
python scripts/migrate.py --statut   # ce qui est appliqué, ce qui manque
python scripts/migrate.py            # applique ce qui manque, dans l'ordre, avec le bon compte
```

Le script lit `.env`, se connecte avec le compte indiqué en tête de chaque fichier
(`-- connexion : admin|staging|integration|mart`), et note chaque fichier appliqué avec son
empreinte dans la table `M1_MIGRATIONS` (compte `system`). Relancé, il ne refait rien.

Sans le script (SQL Developer) : ouvrir chaque fichier dans l'ordre avec la connexion indiquée
en tête, F5. Pour la 000, SQL Developer demande les trois mots de passe (`&staging_pwd`…).

## Les règles

- **Réserver son numéro** auprès du groupe avant d'écrire une migration.
- **Ne jamais modifier une migration appliquée** : écrire la suivante. Le script refuse de
  continuer si un fichier appliqué a changé.
- Une instruction par bloc terminé par `;` en fin de ligne, pas de PL/SQL.
- Les droits entre couches se donnent table par table, par le propriétaire (`GRANT SELECT ON
  seismes_raw TO integration`, connecté en staging).
- Dates utilisées dans une clé : `TIMESTAMP` en UTC, jamais `TIMESTAMP WITH TIME ZONE`
  (ORA-02329).

## Les migrations

| N° | Fichier | Compte | Contenu |
|---|---|---|---|
| 000 | `000_create_schemas.sql` | admin | Les comptes `staging`, `integration`, `mart` et leurs droits minimum |
| 001 | `001_staging_checkpoints.sql` | staging | Où en est chaque connecteur (source, début d'intervalle, curseur) |
| 002 | `002_staging_runs.sql` | staging | Journal des runs : statut, lus, insérés, doublons, rejetés, erreur |
| 003 | `003_staging_seismes_raw.sql` | staging | Séismes USGS bruts, une ligne par séisme |
| 004 | `004_staging_seismes_rejets.sql` | staging | Séismes refusés, avec la raison |
| 005 | `005_staging_eonet_raw.sql` | staging | Événements EONET bruts |
| 006 | `006_staging_eonet_rejets.sql` | staging | Événements EONET refusés |
| 007 | `007_staging_aeroports_raw.sql` | staging | Référentiel OurAirports brut |
| 008 | `008_staging_aeroports_rejets.sql` | staging | Lignes OurAirports refusées |

Prochain numéro libre : **009** (à réserver).

## La base refuse déjà ce qui ne doit pas entrer

`db/demo_refus.sql`, connecté en staging : doublon → `ORA-00001`, payload qui n'est pas du JSON
→ `ORA-40441`, empreinte mal formée ou statut inconnu → `ORA-02290`. Vérifié sur une base neuve
le 18/12/2026, ainsi que : `integration` ne voit pas les tables de `staging` (`ORA-00942`) tant
qu'aucun `GRANT` n'est donné.
