PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    headword TEXT NOT NULL,
    normalized_headword TEXT NOT NULL,
    english_gloss TEXT NOT NULL,
    pos TEXT,
    dialect_tag TEXT NOT NULL,
    domain_tag TEXT,
    source_doc TEXT NOT NULL,
    page_num INTEGER NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'quarantined'
        CHECK (verification_status IN ('quarantined', 'audited', 'rejected')),
    audit_flags TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS examples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER REFERENCES entries(id) ON DELETE SET NULL,
    gwichin_text TEXT NOT NULL,
    english_translation TEXT,
    conllu_metadata TEXT,
    source_doc TEXT NOT NULL,
    page_num INTEGER NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'quarantined'
        CHECK (verification_status IN ('quarantined', 'audited', 'rejected')),
    audit_flags TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
    headword,
    normalized_headword,
    english_gloss,
    dialect_tag UNINDEXED,
    source_doc UNINDEXED,
    verification_status UNINDEXED,
    content='entries',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 0'
);

CREATE TRIGGER IF NOT EXISTS entries_ai AFTER INSERT ON entries BEGIN
    INSERT INTO entries_fts(rowid, headword, normalized_headword, english_gloss, dialect_tag, source_doc, verification_status)
    VALUES (new.id, new.headword, new.normalized_headword, new.english_gloss, new.dialect_tag, new.source_doc, new.verification_status);
END;

CREATE TRIGGER IF NOT EXISTS entries_ad AFTER DELETE ON entries BEGIN
    INSERT INTO entries_fts(entries_fts, rowid, headword, normalized_headword, english_gloss, dialect_tag, source_doc, verification_status)
    VALUES ('delete', old.id, old.headword, old.normalized_headword, old.english_gloss, old.dialect_tag, old.source_doc, old.verification_status);
END;

CREATE TRIGGER IF NOT EXISTS entries_au AFTER UPDATE ON entries BEGIN
    INSERT INTO entries_fts(entries_fts, rowid, headword, normalized_headword, english_gloss, dialect_tag, source_doc, verification_status)
    VALUES ('delete', old.id, old.headword, old.normalized_headword, old.english_gloss, old.dialect_tag, old.source_doc, old.verification_status);
    INSERT INTO entries_fts(rowid, headword, normalized_headword, english_gloss, dialect_tag, source_doc, verification_status)
    VALUES (new.id, new.headword, new.normalized_headword, new.english_gloss, new.dialect_tag, new.source_doc, new.verification_status);
END;
