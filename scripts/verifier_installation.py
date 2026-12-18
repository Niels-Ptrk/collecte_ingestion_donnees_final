"""Vérifie qu'une machine est prête à travailler sur le projet. Ne modifie rien.

Lancer depuis la racine du dépôt, environnement virtuel activé :
    python scripts/verifier_installation.py

Chaque ligne dit OK, ou ce qui manque et comment le corriger. Aucun mot de passe n'est affiché.
"""

import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

VARIABLES = ["DB_DSN", "ORACLE_ADMIN_PWD", "DB_PWD", "INTEGRATION_PWD", "MART_PWD"]
MODULES = ["oracledb", "requests", "pydantic", "dotenv", "prometheus_client", "pytest", "responses"]

problems = 0


def check(ok: bool, label: str, fix: str = "") -> bool:
    global problems
    print(f"  {'OK ' if ok else 'XX '} {label}" + ("" if ok else f"\n       -> {fix}"))
    problems += 0 if ok else 1
    return ok


def main() -> int:
    print("Python")
    check(sys.version_info >= (3, 12), f"version {sys.version.split()[0]} (3.12 ou plus)",
          "installer Python 3.12 ou 3.13 (python.org), puis recréer .venv")
    check(sys.prefix != sys.base_prefix, "environnement virtuel activé",
          "macOS/Linux : source .venv/bin/activate   Windows : .venv\\Scripts\\activate")

    print("Dépendances")
    for module in MODULES:
        try:
            importlib.import_module(module)
            check(True, module)
        except ImportError:
            check(False, module, "pip install -r requirements-dev.txt")

    print("Configuration (.env)")
    env_file = ROOT / ".env"
    if check(env_file.is_file(), ".env présent", "copier .env.example en .env puis le remplir"):
        from dotenv import load_dotenv

        load_dotenv(env_file)
    for name in VARIABLES:
        check(bool(os.environ.get(name, "").strip()), f"{name} renseignée", f"remplir {name} dans .env")
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", ".env"], cwd=ROOT,
                             capture_output=True).returncode == 0
    check(not tracked, ".env n'est pas suivi par Git", "git rm --cached .env  (puis prévenir le groupe)")

    print("Docker")
    docker = shutil.which("docker")
    if check(docker is not None, "docker installé", "installer Docker Desktop"):
        running = subprocess.run([docker, "info"], capture_output=True).returncode == 0
        check(running, "Docker démarré", "lancer Docker Desktop")

    print("Oracle")
    try:
        from ingest.db import connect_as

        for schema in ("staging", "integration", "mart"):
            try:
                with connect_as(schema) as conn:
                    check(True, f"connexion {schema} (Oracle {conn.version})")
            except Exception as exc:  # noqa: BLE001 - on veut afficher toute erreur
                check(False, f"connexion {schema} : {str(exc).splitlines()[0][:100]}",
                      "docker compose up -d oracle, attendre qu'il soit healthy, puis python scripts/migrate.py")
    except Exception as exc:  # noqa: BLE001
        check(False, f"import ingest.db : {exc}", "pip install -r requirements-dev.txt")

    print()
    print("Tout est prêt." if problems == 0 else f"{problems} point(s) à corriger (voir -> ci-dessus).")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
