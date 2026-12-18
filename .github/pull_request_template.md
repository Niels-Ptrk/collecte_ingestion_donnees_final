## Quoi

<!-- Ce que fait cette PR, en deux ou trois lignes. Quelle étape du plan (docs/PLAN_PROJET_FINAL.md) ? -->

## Preuve que ça marche

<!-- Sortie de pytest, d'un run, d'une requête SQL : "1er lancement N lignes, 2e lancement 0". -->

## Checklist

- [ ] Branche dédiée (`feature/`, `fix/`, `docs/`, `chore/`, `refactor/`, `test/`), pas de commit sur `main`
- [ ] Commits en Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`…)
- [ ] `pytest` passe en local
- [ ] Aucun secret : rien dans le code, `.env` non commité
- [ ] Aucune migration déjà appliquée n'a été modifiée (une correction = une nouvelle migration)
- [ ] Numéro de migration réservé auprès du groupe (si la PR en ajoute une)
- [ ] Relancé deux fois : zéro ligne de plus (si la PR touche à l'ingestion ou aux transformations)
- [ ] README ou docs mis à jour si la façon de lancer change
