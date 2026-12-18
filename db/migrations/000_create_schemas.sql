-- connexion : admin
-- Migration 000 : les trois comptes (couches) de l'entrepôt.
-- Les mots de passe ne sont jamais écrits ici : &staging_pwd, &integration_pwd et &mart_pwd sont
-- remplacés au moment d'appliquer, par scripts/migrate.py (depuis .env) ou par SQL Developer
-- (qui les demande à l'écran).

-- Couche brute : les réponses des API telles quelles. Les connecteurs écrivent ici et nulle part ailleurs.
CREATE USER staging IDENTIFIED BY "&staging_pwd" QUOTA UNLIMITED ON users;
GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE TO staging;

-- Couche integration : une ligne par clé métier, typée, dédupliquée.
CREATE USER integration IDENTIFIED BY "&integration_pwd" QUOTA UNLIMITED ON users;
GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE TO integration;

-- Couche mart : une table par question, lue par le tableau de bord.
CREATE USER mart IDENTIFIED BY "&mart_pwd" QUOTA UNLIMITED ON users;
GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE TO mart;

-- Aucun compte ne voit les tables des autres : les droits de lecture seront donnés table par
-- table, par le propriétaire, dans une migration (séance 3).
