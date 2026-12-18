"""Lecture de la configuration : variables d'environnement, ou fichier .env en local.

Les secrets ne sont jamais écrits dans le code : voir .env.example pour la liste des variables.
"""

import os

from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    """Une variable attendue manque : le message dit laquelle et où la mettre."""


def require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"Variable {name} absente : ajoutez-la dans .env (modèle : .env.example)")
    return value
