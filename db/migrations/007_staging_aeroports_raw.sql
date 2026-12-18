-- connexion : staging
-- Migration 007 : le référentiel OurAirports, une ligne par aéroport du CSV.
-- Une ligne = un objet de l'API, tel quel (séance 1). Relancer n'ajoute rien :
-- empreinte SHA-256 du contenu + UNIQUE (source, payload_hash).
CREATE TABLE aeroports_raw (
    id            NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source        VARCHAR2(100) NOT NULL,                              -- 'ourairports'
    endpoint      VARCHAR2(500) NOT NULL,                              -- l'URL appelée
    external_id   VARCHAR2(200) NOT NULL,                              -- identifiant de la source, lisible sans ouvrir le JSON
    ingested_at   TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    run_id        VARCHAR2(100) NOT NULL,
    payload       JSON          NOT NULL,                              -- l'objet brut
    payload_hash  VARCHAR2(64)  NOT NULL,
    CONSTRAINT ck_aeroports_raw_hash CHECK (REGEXP_LIKE(payload_hash, '^[0-9a-f]{64}$')),
    CONSTRAINT uq_aeroports_raw UNIQUE (source, payload_hash)
);
