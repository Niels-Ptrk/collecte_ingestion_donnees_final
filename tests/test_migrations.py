"""Garde-fous sur db/migrations, vérifiés à chaque PR par la CI."""

import pytest

from scripts import migrate

FILES = sorted(migrate.MIGRATIONS.glob("*.sql"))


def test_il_y_a_des_migrations():
    assert FILES


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_chaque_migration_est_nommee_et_dit_son_compte(path):
    assert path.name[:3].isdigit() and path.name[3] == "_"
    migrate.account_of(path.read_text(encoding="utf-8"), path.name)


def test_numeros_uniques():
    numbers = [p.name[:3] for p in FILES]
    assert len(numbers) == len(set(numbers)), "deux migrations ont le même numéro"


def test_aucun_mot_de_passe_en_clair():
    for path in FILES:
        for sql in migrate.statements(path.read_text(encoding="utf-8")):
            if "IDENTIFIED BY" in sql.upper():
                assert '"&' in sql, f"{path.name} : mot de passe écrit en clair"


def test_decoupage_ignore_les_commentaires():
    text = "-- connexion : staging\n-- un ; dans un commentaire\nCREATE TABLE a (x NUMBER);\nGRANT SELECT ON a TO b;\n"
    assert migrate.statements(text) == ["CREATE TABLE a (x NUMBER)", "GRANT SELECT ON a TO b"]


def test_substitution_depuis_l_environnement(monkeypatch):
    valeur = "Abc" + "12345"
    monkeypatch.setenv("DB_PWD", valeur)
    assert migrate.substitute('CREATE USER staging IDENTIFIED BY "&staging_pwd"') == \
        f'CREATE USER staging IDENTIFIED BY "{valeur}"'


def test_variable_inconnue_refusee():
    with pytest.raises(migrate.MigrationError):
        migrate.substitute("SELECT &oubli FROM dual")


def test_entete_obligatoire():
    with pytest.raises(migrate.MigrationError):
        migrate.account_of("CREATE TABLE a (x NUMBER);", "999_test.sql")


def test_empreinte_independante_des_fins_de_ligne_windows():
    assert migrate.checksum("a;\r\nb;\r\n") == migrate.checksum("a;\nb;\n")
