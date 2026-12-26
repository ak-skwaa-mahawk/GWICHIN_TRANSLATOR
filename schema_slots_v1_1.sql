-- Additive migration for Classificatory Stems, S10 Classifiers, and S08-S11 Allomorph Validation
ALTER TABLE verb_slot_vectors ADD COLUMN root_id TEXT DEFAULT NULL;
ALTER TABLE verb_slot_vectors ADD COLUMN stem_class TEXT DEFAULT NULL;
ALTER TABLE verb_slot_vectors ADD COLUMN mode_aspect_tag TEXT DEFAULT 'IMPF';
ALTER TABLE verb_slot_vectors ADD COLUMN validation_warnings_json TEXT NOT NULL DEFAULT '[]';

CREATE INDEX IF NOT EXISTS idx_verb_slots_stem_class ON verb_slot_vectors(stem_class);
CREATE INDEX IF NOT EXISTS idx_verb_slots_root_mode ON verb_slot_vectors(root_id, mode_aspect_tag);
