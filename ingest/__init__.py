"""Connecteurs du pipeline Horizon : une source = un module (usgs, eonet, aeroports).

Briques communes, à réutiliser plutôt qu'à réécrire :
- config      : lecture du .env
- db          : connexion Oracle par schéma (staging, integration, mart)
- http        : GET avec retry, backoff, jitter et Retry-After
- store       : insertion idempotente en staging (empreinte + UNIQUE) et rejets
- checkpoints : où en est un connecteur, écrit après le commit
- runs        : journal des runs (alimente le monitoring)
"""
