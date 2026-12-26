-- Extension to schema.sql for 11-Slot Mathematical Verb Vectors
CREATE TABLE IF NOT EXISTS verb_slot_vectors (
    vector_id INTEGER PRIMARY KEY AUTOINCREMENT,
    surface_gwichin TEXT NOT NULL,
    english_gloss TEXT NOT NULL,
    s01_preverb TEXT DEFAULT '',
    s02_iterative TEXT DEFAULT '',
    s03_distributive TEXT DEFAULT '',
    s04_incorporated TEXT DEFAULT '',
    s05_direct_object TEXT DEFAULT '',
    s06_deictic_subject TEXT DEFAULT '',
    s07_qualifier TEXT DEFAULT '',
    s08_mode_aspect TEXT DEFAULT '',
    s09_subject TEXT DEFAULT '',
    s10_classifier TEXT DEFAULT '',
    s11_stem TEXT NOT NULL,
    math_formula TEXT NOT NULL,
    dialect_tag TEXT DEFAULT 'AK_Western',
    community_tag TEXT DEFAULT 'Circle_99733',
    source_citation TEXT NOT NULL,
    audio_file_path TEXT DEFAULT NULL,
    audit_status TEXT CHECK(audit_status IN ('quarantined', 'audited')) DEFAULT 'quarantined',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_verb_slots_stem ON verb_slot_vectors(s11_stem);
CREATE INDEX IF NOT EXISTS idx_verb_slots_status ON verb_slot_vectors(audit_status);

-- Tightened 11-Slot Mathematical Verb Vector Schema for GWICHIN_TRANSLATOR
CREATE TABLE IF NOT EXISTS verb_slot_vectors (
    vector_id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_vector_id INTEGER DEFAULT NULL REFERENCES verb_slot_vectors(vector_id),
    surface_gwichin TEXT NOT NULL,
    english_gloss TEXT NOT NULL,
    s01_preverb TEXT NOT NULL DEFAULT '',
    s02_iterative TEXT NOT NULL DEFAULT '',
    s03_distributive TEXT NOT NULL DEFAULT '',
    s04_incorporated TEXT NOT NULL DEFAULT '',
    s05_direct_object TEXT NOT NULL DEFAULT '',
    s06_deictic_subject TEXT NOT NULL DEFAULT '',
    s07_qualifier TEXT NOT NULL DEFAULT '',
    s08_mode_aspect TEXT NOT NULL DEFAULT '',
    s09_subject TEXT NOT NULL DEFAULT '',
    s10_classifier TEXT NOT NULL DEFAULT '',
    s11_stem TEXT NOT NULL,
    math_formula TEXT NOT NULL,
    collisions_json TEXT NOT NULL DEFAULT '[]',
    dialect_tag TEXT NOT NULL DEFAULT 'AK_Western',
    community_tag TEXT NOT NULL DEFAULT 'Circle_99733',
    source_citation TEXT NOT NULL,
    audio_file_path TEXT DEFAULT NULL,
    audit_status TEXT NOT NULL CHECK(audit_status IN ('quarantined', 'audited')) DEFAULT 'quarantined',
    created_at_ak TEXT NOT NULL,
    UNIQUE(surface_gwichin, dialect_tag, community_tag, math_formula)
);

CREATE INDEX IF NOT EXISTS idx_verb_slots_stem ON verb_slot_vectors(s11_stem);
CREATE INDEX IF NOT EXISTS idx_verb_slots_comm_status ON verb_slot_vectors(community_tag, audit_status);
CREATE INDEX IF NOT EXISTS idx_verb_slots_parent ON verb_slot_vectors(parent_vector_id);