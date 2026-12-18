# Travailler ensemble sur le dépôt

Règles du groupe (Ganpat, Darryl, Niels), tirées du guide « Bonnes pratiques Git » du cours.
La répartition du travail est dans [docs/PLAN_PROJET_FINAL.md](docs/PLAN_PROJET_FINAL.md),
section 13.

## Le cycle d'une tâche

```bash
git switch main
git pull                                  # partir du main à jour
git switch -c feature/connecteur-usgs     # une branche par tâche
# ... coder, tester ...
python -m pytest                          # les tests passent avant de pousser
git add <fichiers>
git commit -m "feat: lire un intervalle de séismes USGS"
git push -u origin feature/connecteur-usgs
gh pr create --base main                  # ou depuis github.com : le modèle de PR s'affiche
```

Puis : un autre membre relit (rotation : Ganpat relit Darryl, Darryl relit Niels, Niels relit
Ganpat), la CI est verte, et on fusionne avec **« Create a merge commit »**.

## Les règles

| Règle | Pourquoi |
|---|---|
| Jamais de commit direct sur `main` | `main` doit toujours marcher ; tout passe par une PR relue |
| Une branche par tâche : `feature/`, `fix/`, `docs/`, `chore/`, `refactor/`, `test/` | On sait ce que fait une branche en lisant son nom |
| Conventional Commits : `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:` | Un historique lisible, noté par le prof |
| Fusion par **merge commit**, jamais squash ni rebase | Chacun doit pouvoir montrer ses propres commits dans l'historique |
| Petites PR, fusionnées vite | Moins de conflits à trois |
| `git pull` sur `main` et `git merge main` dans sa branche souvent | Les conflits restent petits |
| Ne jamais réécrire l'historique partagé (`push --force` sur `main`) | On effacerait le travail des autres |

## Les migrations à trois

- **Réserver son numéro** avant d'écrire une migration : un message au groupe (« je prends 011 »),
  pour que deux personnes ne prennent jamais le même.
- **On ne modifie jamais une migration déjà fusionnée** : on en écrit une nouvelle. Le script
  `scripts/migrate.py` refuse de continuer si un fichier déjà appliqué a changé.
- Une migration = un fichier, qui commence par `-- connexion : staging` (ou `admin`,
  `integration`, `mart`) pour dire avec quel compte l'appliquer.

## Les secrets

- Les mots de passe vont dans `.env` (ignoré par Git). On versionne seulement `.env.example`, sans
  valeur.
- Dans le code : `ingest.config.require("DB_PWD")`, jamais une valeur écrite en dur.
- Le dépôt est **public** : un mot de passe poussé est un mot de passe perdu, même supprimé
  ensuite. Si ça arrive : le dire au groupe, changer le mot de passe.
- La CI bloque une PR qui contient un `.env` ou un mot de passe en clair.

## Les fichiers partagés

`requirements.txt`, `docker-compose.yml`, `README.md` sont touchés par tout le monde : on y ajoute
des lignes, on ne réorganise pas, et on explique l'ajout dans la PR. Les fichiers sont en UTF-8 avec
des fins de ligne LF (`.editorconfig` et `.gitattributes` s'en chargent ; sous Windows, ne pas
générer de fichier avec `>` dans PowerShell 5, qui écrit en UTF-16).
