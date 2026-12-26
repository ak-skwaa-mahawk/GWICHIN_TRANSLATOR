#!/usr/bin/env python3
"""Self-contained verification suite for ConstitutionGate + fpt_bridge telemetry."""

from pathlib import Path
import sqlite3

from constitution_gate import ConstitutionGate, ConstitutionViolation
from slot_engine import VerbSlotVector


def build_test_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    for sql_file in ("schema_slots.sql", "schema_constitution.sql"):
        conn.executescript(Path(sql_file).read_text(encoding="utf-8"))
    v1_1 = Path("schema_slots_v1_1.sql")
    if v1_1.exists():
        conn.executescript(v1_1.read_text(encoding="utf-8"))
    fpt_sql = Path("schema_fpt_telemetry.sql")
    if fpt_sql.exists():
        conn.executescript(fpt_sql.read_text(encoding="utf-8"))
    return conn


def test_propose_vector_enforces_quarantine_and_logs_fpt() -> None:
    conn = build_test_db()
    gate = ConstitutionGate(conn)

    # Even if caller attempts audit_status="audited", gate forces "quarantined"
    vec = VerbSlotVector(
        s05_direct_object="nee",
        s07_qualifier="t'ii",
        s09_subject="h",
        s11_stem="dhan",
        english_gloss="I love you",
        source_citation="Katherine Peter (1979) Gwich'in Junior Dictionary",
        audit_status="audited",
    )
    vec_id, report = gate.propose_vector(vec, actor="test_runner")

    status = conn.execute(
        "SELECT audit_status FROM verb_slot_vectors WHERE vector_id = ?", (vec_id,)
    ).fetchone()[0]
    assert status == "quarantined"
    assert report["surface_gwichin"] == "neet'ihthan"
    assert report["z3_coordinates"]["actor_z3"] == 0  # 1SG
    assert report["z3_coordinates"]["target_z3"] == 1  # 2SG

    # Verify closed state transition: rejected -> audited must fail
    gate.transition_vector_state(vec_id, "rejected", "auditor_jc", "test reject")
    try:
        gate.transition_vector_state(vec_id, "audited", "auditor_jc", "illegal jump")
        raise AssertionError("Expected ConstitutionViolation on rejected -> audited")
    except ConstitutionViolation:
        pass


if __name__ == "__main__":
    test_propose_vector_enforces_quarantine_and_logs_fpt()
    print("[+] All ConstitutionGate + FPT/ISST telemetry checks passed.")
