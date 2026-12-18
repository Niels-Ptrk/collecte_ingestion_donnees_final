-- connexion : staging
-- Migration 008 : les lignes OurAirports refusées par le contrat de données.
-- La dead-letter queue (séance 3) : ce que le contrat refuse, avec la raison en clair.
-- Le flux continue, rien n'est perdu, et le taux de rejet devient un signal.
CREATE TABLE aeroports_rejets (
    id               NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source           VARCHAR2(100)  NOT NULL,                          -- 'ourairports'
    endpoint         VARCHAR2(500)  NOT NULL,
    external_id      VARCHAR2(200),                                    -- peut manquer : c'est parfois la raison du rejet
    rejected_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    run_id           VARCHAR2(100)  NOT NULL,
    payload          JSON           NOT NULL,
    payload_hash     VARCHAR2(64)   NOT NULL,
    rejection_reason VARCHAR2(2000) NOT NULL,                          -- ex. "mag absente ; latitude hors bornes"
    CONSTRAINT ck_aeroports_rejets_hash CHECK (REGEXP_LIKE(payload_hash, '^[0-9a-f]{64}$')),
    CONSTRAINT uq_aeroports_rejets UNIQUE (source, payload_hash)
);
