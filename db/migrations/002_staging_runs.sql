-- connexion : staging
-- Migration 002 : le journal des runs, une ligne par (run, source) (séances 1 et 5).
-- Tout ce qui écrit laisse une trace ; monitoring/exporter.py en tire volume, erreurs et latence.
CREATE TABLE runs (
    run_id           VARCHAR2(100) NOT NULL,
    source           VARCHAR2(100) NOT NULL,
    intervalle_debut TIMESTAMP,                                        -- UTC
    intervalle_fin   TIMESTAMP,                                        -- UTC, exclu
    debut            TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    fin              TIMESTAMP WITH TIME ZONE,
    statut           VARCHAR2(20)  NOT NULL,
    lus              NUMBER(10) DEFAULT 0 NOT NULL,
    inseres          NUMBER(10) DEFAULT 0 NOT NULL,
    doublons         NUMBER(10) DEFAULT 0 NOT NULL,
    rejetes          NUMBER(10) DEFAULT 0 NOT NULL,
    erreur           VARCHAR2(2000),
    CONSTRAINT pk_runs PRIMARY KEY (run_id, source),
    CONSTRAINT ck_runs_statut CHECK (statut IN ('en_cours', 'succes', 'echec')),
    CONSTRAINT ck_runs_fin CHECK (statut = 'en_cours' OR fin IS NOT NULL),
    CONSTRAINT ck_runs_compteurs CHECK (lus >= 0 AND inseres >= 0 AND doublons >= 0 AND rejetes >= 0)
);
