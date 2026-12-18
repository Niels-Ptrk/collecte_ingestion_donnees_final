-- Démo de l'étape 1 : la base refuse ce qui ne doit pas entrer, SANS Python.
-- À exécuter connecté en staging, dans SQL Developer (F5) : chaque refus affiche son erreur.
-- Rien n'est gardé : la dernière ligne annule tout.

-- 1. Une première ligne, acceptée
INSERT INTO seismes_raw (source, endpoint, external_id, run_id, payload, payload_hash)
VALUES ('usgs', 'demo', 'us7000demo', 'demo', '{"id":"us7000demo"}', RPAD('a', 64, 'a'));

-- 2. La même empreinte une deuxième fois : ORA-00001 (UNIQUE source + payload_hash)
INSERT INTO seismes_raw (source, endpoint, external_id, run_id, payload, payload_hash)
VALUES ('usgs', 'demo', 'us7000demo', 'demo', '{"id":"us7000demo"}', RPAD('a', 64, 'a'));

-- 3. Un payload qui n'est pas du JSON : ORA-40441
INSERT INTO seismes_raw (source, endpoint, external_id, run_id, payload, payload_hash)
VALUES ('usgs', 'demo', 'x', 'demo', 'pas du json', RPAD('b', 64, 'b'));

-- 4. Une empreinte mal formée : ORA-02290 (CHECK ck_seismes_raw_hash)
INSERT INTO seismes_raw (source, endpoint, external_id, run_id, payload, payload_hash)
VALUES ('usgs', 'demo', 'x', 'demo', '{}', 'abc');

-- 5. Un statut de run inconnu : ORA-02290 (CHECK ck_runs_statut)
INSERT INTO runs (run_id, source, statut) VALUES ('demo', 'usgs', 'fini');

ROLLBACK;
