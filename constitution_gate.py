#!/usr/bin/env python3
"""
constitution_gate.py — Single Application-Layer Compliance Gate (with FPT/ISST Telemetry)
Repository: https://github.com

Enforces:
  1. Mandatory provenance (source_doc / citation + dialect/orthography coordinates)
  2. Closed state transitions (quarantined -> audited -> rejected)
  3. Explicit lattice version declaration (v1.0_athabaskan_11slot)
  4. Automatic d=3 Z_3 person-coordinate & ISST coherence telemetry logging via fpt_bridge.py
     (Note: Passing the ISST mathematical gate provides an audit priority signal,
      but human audit promotion is still strictly required before status='audited'.)
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo
import json
import sqlite3

from fpt_bridge import compute_isst_coherence
from slot_engine import VerbSlotVector, ingest_vectors

AK_TZ = ZoneInfo("America/Anchorage")
VALID_STATES = {"quarantined", "audited", "rejected"}


class ConstitutionViolation(Exception):
    """Raised whenever a proposed write violates the engine's invariant rules."""


@dataclass(frozen=True)
class ProjectionProposal:
    canonical_vector_id: int
    dialect_tag: str
    community_tag: str
    orthography_system: str  # e.g., 'Modern_1979_Peter', 'McDonald_1898', 'IPA_Phonetic'
    projected_surface: str
    source_doc: str
    page_num: Optional[int] = None
    phonetic_cadence: Optional[str] = None


class ConstitutionGate:
    """Single compliance gate for all writes into GWICHIN_TRANSLATOR."""

    def __init__(self, conn: sqlite3.Connection, lattice_version: str = "v1.0_athabaskan_11slot"):
        self.conn = conn
        self.lattice_version = lattice_version
        self._verify_lattice_exists()
        self._has_fpt_columns = self._check_fpt_telemetry_columns()

    def _verify_lattice_exists(self) -> None:
        row = self.conn.execute(
            "SELECT lattice_version FROM lattice_versions WHERE lattice_version = ?",
            (self.lattice_version,),
        ).fetchone()
        if not row:
            raise ConstitutionViolation(f"Unknown lattice version: {self.lattice_version}")

    def _check_fpt_telemetry_columns(self) -> bool:
        cols = {
            row[1]
            for row in self.conn.execute("PRAGMA table_info(constitution_audit_log)").fetchall()
        }
        return {"z3_actor", "z3_target", "isst_intensity", "isst_gate_pass", "telemetry_json"}.issubset(cols)

    def propose_vector(
        self, vector: VerbSlotVector, actor: str = "active_generator"
    ) -> Tuple[int, Dict]:
        """
        Routes any newly generated or ingested VerbSlotVector through the compliance gate:
          1. Validates mandatory provenance & core S11 stem.
          2. Computes d=3 Z_3 coordinates and ISST coherence telemetry via fpt_bridge.
          3. Forces audit_status='quarantined' so nothing skips human audit.
          4. Records full telemetry in constitution_audit_log.
        Returns (vector_id, fpt_report).
        """
        if not vector.source_citation or not vector.source_citation.strip():
            raise ConstitutionViolation("Provenance is mandatory: source_citation cannot be empty.")
        if not vector.dialect_tag or not vector.dialect_tag.strip():
            raise ConstitutionViolation("Dialect coordinate is mandatory.")
        if not vector.s11_stem or not vector.s11_stem.strip():
            raise ConstitutionViolation("Morphological path requires a non-empty S11 core stem.")

        fpt_report = compute_isst_coherence(vector)
        gate_info = fpt_report["isst_gate"]
        z3_info = fpt_report["z3_coordinates"]

        # Constitutional Invariant: Active proposals ALWAYS land in quarantine first
        vector.audit_status = "quarantined"
        ids = ingest_vectors(self.conn, [vector])
        vec_id = ids[0]

        gate_tag = "ISST_PASS" if gate_info["gate_pass"] else "ISST_HOLD"
        reason = (
            f"Ingested under {self.lattice_version} | {gate_tag} "
            f"(S={gate_info['intensity_S']}, Z3={z3_info['actor_z3']}->{z3_info['target_z3']}) | "
            f"source={vector.source_citation}"
        )

        self._log_transition(
            target_table="verb_slot_vectors",
            target_id=vec_id,
            old_status=None,
            new_status="quarantined",
            actor=actor,
            reason=reason,
            fpt_report=fpt_report,
        )
        return vec_id, fpt_report

    def add_projection(self, proposal: ProjectionProposal, actor: str = "community_contributor") -> int:
        """
        Attaches a dialect or historical orthography projection (e.g., McDonald 1898 vs. 1979 Peter)
        as data mapped to an existing canonical vector—always starting in 'quarantined'.
        """
        if not proposal.source_doc or not proposal.source_doc.strip():
            raise ConstitutionViolation("Projection requires explicit source_doc provenance.")

        now_ak = datetime.now(AK_TZ).isoformat()
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT INTO orthography_projections (
                    canonical_vector_id, dialect_tag, community_tag, orthography_system,
                    projected_surface, phonetic_cadence, source_doc, page_num,
                    verification_status, created_at_ak
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'quarantined', ?)
                ON CONFLICT(canonical_vector_id, dialect_tag, community_tag, orthography_system, projected_surface)
                DO UPDATE SET phonetic_cadence = COALESCE(excluded.phonetic_cadence, orthography_projections.phonetic_cadence)
                RETURNING projection_id;
                """,
                (
                    proposal.canonical_vector_id,
                    proposal.dialect_tag,
                    proposal.community_tag,
                    proposal.orthography_system,
                    proposal.projected_surface,
                    proposal.phonetic_cadence,
                    proposal.source_doc,
                    proposal.page_num,
                    now_ak,
                ),
            )
            proj_id = cur.fetchone()[0]

        self._log_transition(
            target_table="orthography_projections",
            target_id=proj_id,
            old_status=None,
            new_status="quarantined",
            actor=actor,
            reason=f"Projection ({proposal.orthography_system} / {proposal.dialect_tag}) from {proposal.source_doc}",
        )
        return proj_id

    def transition_vector_state(
        self, vector_id: int, new_status: str, auditor: str, reason: str
    ) -> None:
        """Enforces closed state transitions with full audit logging."""
        if new_status not in VALID_STATES:
            raise ConstitutionViolation(f"Invalid state '{new_status}'. Must be in {VALID_STATES}.")

        row = self.conn.execute(
            "SELECT audit_status FROM verb_slot_vectors WHERE vector_id = ?", (vector_id,)
        ).fetchone()
        if not row:
            raise ConstitutionViolation(f"Vector #{vector_id} does not exist.")

        old_status = row[0]
        if old_status == "rejected" and new_status == "audited":
            raise ConstitutionViolation("Cannot jump directly from 'rejected' to 'audited'.")

        with self.conn:
            self.conn.execute(
                "UPDATE verb_slot_vectors SET audit_status = ? WHERE vector_id = ?",
                (new_status, vector_id),
            )

        self._log_transition("verb_slot_vectors", vector_id, old_status, new_status, auditor, reason)

    def _log_transition(
        self,
        target_table: str,
        target_id: int,
        old_status: Optional[str],
        new_status: str,
        actor: str,
        reason: str,
        fpt_report: Optional[Dict] = None,
    ) -> None:
        now_ak = datetime.now(AK_TZ).isoformat()
        with self.conn:
            if self._has_fpt_columns and fpt_report is not None:
                z3 = fpt_report["z3_coordinates"]
                isst = fpt_report["isst_gate"]
                self.conn.execute(
                    """
                    INSERT INTO constitution_audit_log (
                        target_table, target_id, old_status, new_status, actor, reason, recorded_at_ak,
                        z3_actor, z3_target, isst_intensity, isst_gate_pass, telemetry_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        target_table,
                        target_id,
                        old_status,
                        new_status,
                        actor,
                        reason,
                        now_ak,
                        z3["actor_z3"],
                        z3["target_z3"],
                        isst["intensity_S"],
                        1 if isst["gate_pass"] else 0,
                        json.dumps(fpt_report, ensure_ascii=False),
                    ),
                )
            else:
                self.conn.execute(
                    """
                    INSERT INTO constitution_audit_log (
                        target_table, target_id, old_status, new_status, actor, reason, recorded_at_ak
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (target_table, target_id, old_status, new_status, actor, reason, now_ak),
                )
