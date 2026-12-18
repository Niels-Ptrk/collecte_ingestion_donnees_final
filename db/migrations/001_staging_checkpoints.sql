-- connexion : staging
-- Migration 001 : où en est chaque connecteur, pour reprendre après une panne (séance 2).
-- Écrit APRÈS le commit des données (ingest/checkpoints.py).
-- Dates en TIMESTAMP UTC : un TIMESTAMP WITH TIME ZONE est interdit dans une clé (ORA-02329).
CREATE TABLE checkpoints (
    source           VARCHAR2(100)  NOT NULL,                          -- 'usgs', 'eonet'
    intervalle_debut TIMESTAMP      NOT NULL,                          -- début de l'intervalle lu, en UTC
    curseur          VARCHAR2(4000) NOT NULL,                          -- offset de page, date ou jeton
    updated_at       TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_checkpoints PRIMARY KEY (source, intervalle_debut)
);
