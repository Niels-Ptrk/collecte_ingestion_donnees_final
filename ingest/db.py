"""Connexion Oracle : un compte par usage, avec le minimum de droits (séances 1 et 5).

- staging     : les connecteurs écrivent ici, et nulle part ailleurs
- integration : lit les tables staging accordées une à une
- mart        : lit les tables integration accordées une à une
"""

import oracledb

from ingest.config import require

# Schéma -> variable d'environnement qui porte son secret
SECRETS = {"staging": "DB_PWD", "integration": "INTEGRATION_PWD", "mart": "MART_PWD"}


def connect_as(schema: str) -> oracledb.Connection:
    if schema not in SECRETS:
        raise ValueError(f"schéma inconnu : {schema} (attendu : {', '.join(SECRETS)})")
    secret, dsn = require(SECRETS[schema]), require("DB_DSN")
    return oracledb.connect(f"{schema}/{secret}@{dsn}")
