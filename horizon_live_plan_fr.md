# Horizon Live : plan du projet

18 déc. 2026

Horizon Live est une application web qui montre la planète en direct sur un globe 3D, puis zoome jusqu'à vous dire ce qu'il y a dans le ciel au-dessus de votre tête. Elle peut être construite entièrement avec des sources de données gratuites, pour un projet personnel et non commercial.

## L'idée

L'horizon, c'est là où la Terre et le ciel se rejoignent, et l'application relie les deux en un seul zoom continu.

- **Vue Terre :** un globe 3D qui tourne lentement, avec en direct les séismes, tempêtes, feux de forêt, volcans, aurores, avions et la Station spatiale internationale (ISS). Les séismes récents émettent des ondes, si bien que la planète semble avoir un pouls.
- **Vue Ciel :** touchez « Qu'y a-t-il au-dessus de moi ? » et le globe plonge vers votre position. Pointez votre téléphone vers un avion pour voir son modèle, sa compagnie, sa destination et si des nuages le cachent.

Un moment type : vous entendez un avion, levez votre téléphone et lisez « Airbus A320, Genève vers Paris ». Puis vous dézoomez et voyez tous les autres avions en vol.

Le projet s'adresse aux curieux qui aiment les cartes, la météo et l'aviation. C'est aussi une pièce de portfolio qui montre l'ingestion de données en temps réel, le travail géospatial et une interface soignée.

## Sources de données

Dix sources gratuites couvrent les deux vues, et seul OpenSky demande un compte.

| Source | Ce qu'elle fournit | Vue | Rafraîchissement prévu |
|---|---|---|---|
| USGS | Séismes | Terre | 1 min |
| NASA EONET | Tempêtes, feux de forêt, volcans | Terre | 15 min |
| NOAA SWPC | Grille de prévision des aurores | Les deux | 5 min |
| OpenSky | Positions des avions en direct | Les deux | 2 min pour le monde, 30 s près de vous |
| CelesTrak | Données d'orbite de l'ISS | Les deux | Quelques fois par jour |
| adsbdb | Modèle d'avion, compagnie et trajet | Ciel | Quand vous sélectionnez un avion |
| Open-Meteo | Couverture nuageuse | Ciel | 15 min |
| OpenFreeMap | Tuiles de carte issues d'OpenStreetMap | Les deux | Quand la carte bouge |
| Nominatim | Recherche de lieux sur OpenStreetMap | Les deux | Quand vous cherchez |
| OurAirports | Noms et positions des aéroports (CSV) | Les deux | Téléchargement mensuel |

## Comment tout s'articule

Le backend collecte tout une seule fois et sert les deux vues.

```text
 Flux gratuits                    Backend (FastAPI)                    Navigateur (React + MapLibre)
 ─────────────                    ─────────────────                    ─────────────────────────────
 USGS, EONET, NOAA SWPC  ──┐
 OpenSky, CelesTrak      ──┼──>  collecteurs en tâche ──> mémoire  ──>  Vue Terre (globe 3D)
 Open-Meteo              ──┘     de fond    │        (direct)      ──>  Vue Ciel (au-dessus de moi)
 OurAirports (CSV)       ─────>             └──> PostgreSQL + PostGIS
 adsbdb, Nominatim       <────  interrogés à la demande, mis en cache
 Tuiles OpenFreeMap      ────────────────────────────────────────────>  chargées directement par la carte
```

Si un flux tombe, le backend continue de servir sa dernière copie valide et l'application signale la couche concernée comme retardée.

## Technologies

La pile reste proche de Transit Radar : Python derrière, React devant.

| Partie | Choix | Pourquoi |
|---|---|---|
| Frontend | React avec Vite | Déjà utilisé dans Transit Radar |
| Carte | MapLibre GL JS | Dessine le globe et le plan des rues dans un seul moteur, le zoom ne casse donc jamais |
| Backend | FastAPI (Python) | Interroge les flux en tâche de fond et sert une seule API propre |
| Données en direct | Mémoire du backend | Les positions sont périmées en quelques secondes, les stocker n'apporte rien |
| Base de données | PostgreSQL avec PostGIS | Garde l'historique et répond à « qu'y a-t-il près de ce point ? » |
| Capteurs du téléphone | Position, boussole et mouvement du navigateur | Pas besoin de store ; demande HTTPS et l'autorisation de l'utilisateur |

Le navigateur reçoit ses données en direct de notre backend, jamais des flux eux-mêmes. Cela garde les identifiants OpenSky privés et permet à de nombreux visiteurs de partager les mêmes appels.

## Base de données

Trois petites tables suffisent, et la première version fonctionne sans aucune.

| Table | Contenu | Colonnes clés | Nécessaire à partir de |
|---|---|---|---|
| events | Séismes, tempêtes, feux et volcans | source, source_id, type, title, magnitude, started_at, updated_at, position | Étape 3 |
| airports | Noms et positions issus d'OurAirports | icao, name, city, position | Étape 4 |
| sightings | Avions repérés par un utilisateur (facultatif) | icao24, callsign, seen_at | Après l'étape 5 |

USGS et EONET révisent tous deux leurs événements après publication. Une clé unique sur source et source_id fait qu'une révision met à jour la ligne existante au lieu d'ajouter un doublon.

Les avions, aurores, nuages et l'ISS restent en mémoire. Les trajets des vols sont consultés en direct et non stockés, à cause de la licence d'adsbdb.

## Plan de construction

Chaque étape se termine par quelque chose qui fonctionne et qu'on peut montrer.

| Étape | Ce qu'on construit | Terminé quand |
|---|---|---|
| 1. Globe vivant | Séismes, tempêtes, feux de forêt, volcans et aurores sur le globe | Les cinq couches affichent des données en direct et un flux en panne ne casse pas la page |
| 2. Avions et ISS | Couches OpenSky et CelesTrak, avec un mouvement fluide entre deux mises à jour | Les avions glissent et le quota quotidien d'OpenSky n'est jamais dépassé |
| 3. Curseur temporel | PostgreSQL, la table events et un contrôle de relecture | On peut rejouer chaque événement depuis le début de la collecte |
| 4. Au-dessus de moi ? | La plongée vers votre position et la liste des avions au-dessus, avec modèle, trajet et nuages | La liste correspond aux avions visibles dehors |
| 5. Pointer et identifier | La boussole et les capteurs de mouvement associent la direction du téléphone à un avion | Il nomme le bon avion sur un vrai iPhone et un vrai téléphone Android |

Le code de l'étape 1 est écrit. Sa logique backend et son interface ont été testées avec des données d'exemple ; les flux en direct et le globe lui-même doivent encore être lancés une première fois sur un ordinateur connecté à Internet.

L'étape 5 est la plus difficile, car les boussoles des téléphones dérivent et les avions bougent entre deux mises à jour. La liste de l'étape 4 reste la solution de repli.

Idées pour plus tard : utiliser la hauteur des bâtiments d'OpenStreetMap pour dire quand un avion est caché, ajouter un son de battement de cœur pour les séismes et tenir un carnet des avions repérés.

## Répartition de l'application entre les trois membres

Mêmes membres A, B et C que dans le plan du projet final (`docs/PLAN_PROJET_FINAL.md`), noms à
remplir. Chacun garde dans l'application le domaine qu'il porte dans le pipeline : A les séismes
et le backend, B l'interface et les événements naturels, C les avions et les aéroports.

| | **Membre A** : ____________ | **Membre B** : ____________ | **Membre C** : ____________ |
|---|---|---|---|
| **Son rôle** | Backend | Frontend et globe | Avions, ISS et vue Ciel |
| **Socle commun** | Squelette FastAPI, collecteurs en tâche de fond, cache mémoire, « dernière copie valide » et signal « retardé » par couche | Squelette React + Vite, globe MapLibre, zoom continu globe → rue, menu des couches, badge « retardé », crédits OpenStreetMap et Open-Meteo | Contrat d'API entre front et back (schéma OpenAPI généré par FastAPI) et données d'exemple pour que chacun travaille sans réseau |
| **Étape 1 – Globe vivant** | Couche séismes USGS (backend) + ondes des séismes récents (avec B) | Couches EONET (tempêtes, feux, volcans) et aurores NOAA, du backend à l'affichage | Tests de résistance : un flux en panne ne casse pas la page |
| **Étape 2 – Avions et ISS** | Budget de crédits OpenSky côté backend (compteur, arrêt avant 4 000 par jour) | Animation fluide des avions entre deux mises à jour | Collecteurs OpenSky et CelesTrak, calcul de l'orbite de l'ISS, couches avions et ISS |
| **Étape 3 – Curseur temporel** | PostgreSQL + PostGIS, table `events` (clé unique `source, source_id`), API d'historique | Contrôle de relecture (curseur, lecture, vitesse) | Table `airports` chargée depuis OurAirports |
| **Étape 4 – Au-dessus de moi ?** | Position arrondie côté backend (vie privée), mise en cache des réponses Nominatim (1 requête/s) | Plongée vers la position, recherche de lieux, liste des avions au-dessus | Calcul des avions au-dessus d'un point, modèle et trajet via adsbdb (non stockés), nuages Open-Meteo |
| **Étape 5 – Pointer et identifier** | HTTPS en local et hébergement de test | Lecture de la boussole et des capteurs de mouvement dans le navigateur, autorisations | Calcul de la direction et de l'élévation de chaque avion, choix de l'avion visé |
| **Teste sur** | Ordinateur | iPhone | Téléphone Android |
| **Relit les PR de** | B | C | A |

Comment on travaille :

- **Le contrat d'API d'abord** : C le publie au début, avec des données d'exemple. B peut alors
  construire l'interface sans attendre le backend de A, et A peut coder le backend sans interface.
- **Mêmes règles Git que le cours** : une branche par fonctionnalité (`feature/couche-seismes`,
  `feature/avions-iss`…), une PR relue par un autre membre, fusion par merge commit, jamais de
  commit direct sur `main`.
- **Secrets** : les identifiants OpenSky restent dans `.env` côté backend, jamais dans le front ni
  dans Git.
- **Le code de l'étape 1 déjà écrit** est repris : A en récupère la partie backend, B la partie
  interface.
- **L'étape 5 se fait à deux** (B et C), parce qu'elle mêle capteurs du téléphone et calcul de
  position. La liste de l'étape 4 reste la solution de repli.
- **Lien avec le projet du cours** : les séismes et événements que le pipeline range en
  integration sont les mêmes que ceux de la table `events`. L'étape 3 de l'application peut s'en
  servir plus tard, sans refaire la collecte.

## Limites et règles

Le quota quotidien d'OpenSky est la principale limite à la croissance.

- **Quota OpenSky :** un compte gratuit reçoit 4 000 crédits par jour. Les mises à jour mondiales toutes les 2 minutes en consomment 2 880 (720 appels à 4 crédits). Les 1 120 restants couvrent environ 9 heures de vue Ciel sur une zone, à raison d'un appel toutes les 30 secondes.
- **Usage non commercial :** OpenSky et Open-Meteo ne sont gratuits que pour les projets non commerciaux. Des publicités ou des fonctions payantes demanderaient de nouveaux accords.
- **Trajets des vols :** les données de trajet d'adsbdb ne peuvent pas être copiées dans une autre base sans autorisation. Certains vols n'auront pas de trajet.
- **Recherche de lieux :** Nominatim autorise une requête par seconde pour toute l'application, sans recherche à la frappe. Les résultats doivent être mis en cache.
- **Crédits sur la carte :** afficher « © les contributeurs d'OpenStreetMap » et créditer Open-Meteo.
- **La foudre en direct est exclue :** Blitzortung ne propose pas ses données aux sites extérieurs.
- **Vie privée :** ne jamais enregistrer la position d'un utilisateur. N'envoyer au backend qu'une position arrondie, et calculer l'angle de visée exact sur le téléphone.
- **Sécurité :** l'application sert la curiosité, pas les décisions d'urgence ou de vol.

## Questions ouvertes

- [ ] Le nom Horizon Live est-il libre comme nom de domaine, sur GitHub, dans les stores et comme marque ?
- [ ] Où l'application sera-t-elle hébergée ?
- [ ] Le code sera-t-il public sur GitHub ?

## Sources

Les noms des sources dans le tableau des données renvoient vers chaque fournisseur. Les quotas et conditions ont été vérifiés via des résultats de recherche web le 18 décembre 2026 : lisez les conditions complètes de chaque fournisseur avant le lancement. Autres pages utilisées :

- Résumé des conditions d'utilisation d'OpenSky
- Note sur la licence des données de trajet d'adsbdb
- Les limites de Nominatim en bref
- Réponse du forum Blitzortung sur l'accès aux données
