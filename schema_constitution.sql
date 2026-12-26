-- schema_constitution.sql
-- Enforces the Invariant Core Constitution at the SQLite storage layer.
PRAGMA foreign_keys = ON;

-- 1. Versioned Morphological Slot Lattice Registry
CREATE TABLE IF NOT EXISTS lattice_versions (
    lattice_version TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    slot_schema_json TEXT NOT NULL,
    is_locked INTEGER NOT NULL CHECK(is_locked IN (0, 1)) DEFAULT 1,
    created_at_ak TEXT NOT NULL
);

INSERT OR IGNORE INTO lattice_versions (lattice_version, description, slot_schema_json, is_locked, created_at_ak)
VALUES (
    'v1.0_athabaskan_11slot',
    'Standard 11-slot Gwich''in Disjunct (S01-S04) # Conjunct (S05-S10) + Core Stem (S11) lattice',
    '["S01_Preverb","S02_Iterative","S03_Distributive","S04_Incorporated","S05_DirectObject","S06_DeicticSubject","S07_Qualifier","S08_ModeAspect","S09_Subject","S10_Classifier","S11_VerbStem"]',
    1,
    '2026-12-25T21:46:00-09:00'
);

-- 2. Dialect & Orthography Coordinate Space (Projections as Data, Not Code)
CREATE TABLE IF NOT EXISTS orthography_projections (
    projection_id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_vector_id INTEGER NOT NULL REFERENCES verb_slot_vectors(vector_id),
    dialect_tag TEXT NOT NULL,          -- e.g., 'AK_Western', 'CA_Eastern'
    community_tag TEXT NOT NULL,        -- e.g., 'Circle_99733', 'Fort_Yukon', 'Old_Crow'
    orthography_system TEXT NOT NULL,   -- e.g., 'Modern_1979_Peter', 'McDonald_1898', 'IPA_Phonetic'
    projected_surface TEXT NOT NULL,
    phonetic_cadence TEXT DEFAULT NULL,
    source_doc TEXT NOT NULL CHECK(length(trim(source_doc)) > 0),
    page_num INTEGER DEFAULT NULL,
    verification_status TEXT NOT NULL CHECK(verification_status IN ('quarantined', 'audited', 'rejected')) DEFAULT 'quarantined',
    created_at_ak TEXT NOT NULL,
    UNIQUE(canonical_vector_id, dialect_tag, community_tag, orthography_system, projected_surface)
);

-- 3. Immutable Audit & State-Transition Ledger (Continuous Compliance Log)
CREATE TABLE IF NOT EXISTS constitution_audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_table TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    old_status TEXT,
    new_status TEXT NOT NULL CHECK(new_status IN ('quarantined', 'audited', 'rejected')),
    actor TEXT NOT NULL,
    reason TEXT NOT NULL,
    recorded_at_ak TEXT NOT NULL
);

-- 4. Trigger: Block Anonymous Provenance on Vector Inserts
CREATE TRIGGER IF NOT EXISTS trg_enforce_vector_provenance
BEFORE INSERT ON verb_slot_vectors
BEGIN
    SELECT CASE
        WHEN NEW.source_citation IS NULL OR length(trim(NEW.source_citation)) = 0
        THEN RAISE(ABORT, 'CONSTITUTION_VIOLATION: Mandatory provenance (source_citation) missing.')
        WHEN NEW.dialect_tag IS NULL OR length(trim(NEW.dialect_tag)) = 0
        THEN RAISE(ABORT, 'CONSTITUTION_VIOLATION: Dialect coordinate (dialect_tag) required.')
    END;
END;

-- 5. Trigger: Enforce Closed Verification State Machine on verb_slot_vectors
-- Blocks jumping directly from 'rejected' to 'audited' without re-quarantining first.
CREATE TRIGGER IF NOT EXISTS trg_enforce_vector_state_machine
BEFORE UPDATE OF audit_status ON verb_slot_vectors
BEGIN
    SELECT CASE
        WHEN OLD.audit_status = 'rejected' AND NEW.audit_status = 'audited'
        THEN RAISE(ABORT, 'CONSTITUTION_VIOLATION: Rejected forms must return to quarantined before audited.')
    END;
END;
