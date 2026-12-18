"""Applique les migrations de db/migrations, dans l'ordre, chacune avec le bon compte.

Lancer depuis la racine du dépôt, environnement virtuel activé :
    python scripts/migrate.py            applique celles qui manquent
    python scripts/migrate.py --statut   montre ce qui est appliqué, ce qui manque

Fonctionne sous macOS, Linux et Windows, sans sqlplus. Règles :
- chaque fichier commence par "-- connexion : admin|staging|integration|mart" ;
- une instruction par bloc terminé par ";" en fin de ligne (pas de PL/SQL) ;
- un fichier appliqué est noté avec son empreinte dans la table M1_MIGRATIONS (compte admin) ;
  s'il a été modifié depuis, le script s'arrête : on ne modifie jamais une migration appliquée,
  on en écrit une nouvelle ;
- &staging_pwd, &integration_pwd, &mart_pwd sont remplacés par DB_PWD, INTEGRATION_PWD,
  MART_PWD du .env. Le SQL n'est jamais affiché, pour ne pas imprimer de secret.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import oracledb  # noqa: E402

from ingest.config import require  # noqa: E402
from ingest.db import connect_as  # noqa: E402

MIGRATIONS = ROOT / "db" / "migrations"
HEADER = re.compile(r"^--\s*connexion\s*:\s*(admin|staging|integration|mart)\s*$", re.MULTILINE)
SUBSTITUTIONS = {"&staging_pwd": "DB_PWD", "&integration_pwd": "INTEGRATION_PWD", "&mart_pwd": "MART_PWD"}
TRACKING_DDL = (
    "CREATE TABLE IF NOT EXISTS m1_migrations ("
    " fichier VARCHAR2(200) PRIMARY KEY,"
    " empreinte VARCHAR2(64) NOT NULL,"
    " compte VARCHAR2(30) NOT NULL,"
    " applique_le TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL)"
)


class MigrationError(RuntimeError):
    pass


def account_of(text: str, name: str) -> str:
    match = HEADER.search(text)
    if not match:
        raise MigrationError(f"{name} : première ligne attendue « -- connexion : admin|staging|integration|mart »")
    return match.group(1)


def statements(text: str) -> list[str]:
    """Découpe sur les ";" de fin de ligne, en ignorant les lignes de commentaire."""
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    parts = re.split(r";\s*$", "\n".join(lines), flags=re.MULTILINE)
    return [part.strip() for part in parts if part.strip()]


def substitute(sql: str) -> str:
    for placeholder, variable in SUBSTITUTIONS.items():
        if placeholder in sql:
            sql = sql.replace(placeholder, require(variable).replace('"', ""))
    if "&" in re.sub(r"'[^']*'", "", sql):
        raise MigrationError("variable de substitution inconnue (&...) dans une migration")
    return sql


def checksum(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def connect(account: str) -> oracledb.Connection:
    if account == "admin":
        return oracledb.connect(f"system/{require('ORACLE_ADMIN_PWD')}@{require('DB_DSN')}")
    return connect_as(account)


def applied(admin: oracledb.Connection) -> dict[str, str]:
    with admin.cursor() as cursor:
        cursor.execute(TRACKING_DDL)
        cursor.execute("SELECT fichier, empreinte FROM m1_migrations")
        return dict(cursor.fetchall())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--statut", action="store_true", help="afficher l'état sans rien appliquer")
    args = parser.parse_args()

    files = sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))
    numbers = [f.name[:3] for f in files]
    duplicates = sorted({n for n in numbers if numbers.count(n) > 1})
    if duplicates:
        raise MigrationError(f"numéro(s) utilisé(s) deux fois : {', '.join(duplicates)} (réserver son numéro)")

    with connect("admin") as admin:
        done = applied(admin)
        pending = 0
        for path in files:
            text = path.read_text(encoding="utf-8")
            account = account_of(text, path.name)
            if path.name in done:
                if done[path.name] != checksum(text):
                    raise MigrationError(
                        f"{path.name} a été modifiée après avoir été appliquée. On ne modifie jamais une "
                        "migration appliquée : annuler la modification et écrire une nouvelle migration."
                    )
                if args.statut:
                    print(f"  appliquée  {path.name}")
                continue
            pending += 1
            if args.statut:
                print(f"  à faire    {path.name}  ({account})")
                continue
            parts = statements(text)
            with connect(account) as conn, conn.cursor() as cursor:
                for number, sql in enumerate(parts, 1):
                    try:
                        cursor.execute(substitute(sql))
                    except oracledb.DatabaseError as exc:
                        raise MigrationError(
                            f"{path.name}, instruction {number}/{len(parts)} : {str(exc).splitlines()[0]}"
                            + ("\n  (les instructions précédentes de ce fichier sont déjà passées : "
                               "les défaire à la main avant de relancer)" if number > 1 else "")
                        ) from None
                conn.commit()
            with admin.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO m1_migrations (fichier, empreinte, compte) VALUES (:1, :2, :3)",
                    [path.name, checksum(text), account],
                )
            admin.commit()
            print(f"  appliquée  {path.name}  ({account}, {len(parts)} instruction(s))")

    if args.statut:
        print(f"{len(files) - pending} appliquée(s), {pending} à faire")
    else:
        print("Base à jour." if pending == 0 else f"{pending} migration(s) appliquée(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (MigrationError, oracledb.Error) as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        sys.exit(1)
