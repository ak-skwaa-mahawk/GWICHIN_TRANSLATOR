-- schema_fpt_telemetry.sql
-- Additive telemetry columns for d=3 Z_3 coordinates & ISST coherence gating
ALTER TABLE constitution_audit_log ADD COLUMN z3_actor INTEGER DEFAULT NULL;
ALTER TABLE constitution_audit_log ADD COLUMN z3_target INTEGER DEFAULT NULL;
ALTER TABLE constitution_audit_log ADD COLUMN isst_intensity REAL DEFAULT NULL;
ALTER TABLE constitution_audit_log ADD COLUMN isst_gate_pass INTEGER DEFAULT NULL CHECK(isst_gate_pass IN (0, 1));
ALTER TABLE constitution_audit_log ADD COLUMN telemetry_json TEXT NOT NULL DEFAULT '{}';
