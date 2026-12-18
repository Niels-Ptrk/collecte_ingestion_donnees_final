-- connexion : staging
-- Migration 003 : les séismes USGS, une ligne par séisme (une révision = une ligne de plus).
-- Une ligne = un objet de l'API, tel quel (séance 1). Relancer n'ajoute rien :
-- empreinte SHA-256 du contenu + UNIQUE (source, payload_hash).
CREATE TABLE seismes_raw (
    id            NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source        VARCHAR2(100) NOT NULL,                              -- 'usgs'
    endpoint      VARCHAR2(500) NOT NULL,                              -- l'URL appelée
    external_id   VARCHAR2(200) NOT NULL,                              -- identifiant de la source, lisible sans ouvrir le JSON
    ingested_at   TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    run_id        VARCHAR2(100) NOT NULL,
    payload       JSON          NOT NULL,                              -- l'objet brut
    payload_hash  VARCHAR2(64)  NOT NULL,
    CONSTRAINT ck_seismes_raw_hash CHECK (REGEXP_LIKE(payload_hash, '^[0-9a-f]{64}$')),
    CONSTRAINT uq_seismes_raw UNIQUE (source, payload_hash)
);
