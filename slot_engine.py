from datetime import datetime
from zoneinfo import ZoneInfo
import json
import sqlite3
from typing import List, Optional

AK_TZ = ZoneInfo("America/Anchorage")


def now_ak_iso() -> str:
    """Returns current Alaska time (AKST/AKDT) in ISO-8601 format."""
    return datetime.now(AK_TZ).isoformat(timespec="seconds")


def init_db(conn: sqlite3.Connection, schema_sql: str) -> None:
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(schema_sql)
    conn.commit()


def invert_vector(v: VerbSlotVector) -> VerbSlotVector:
    """
    Directional Symmetry Operator T(V):
    Swaps Attacker (S09) and Defender (S04 incorporated target or S05 direct object)
    for 1st/2nd person pairs while preserving the stem, mode, and provenance.
    """
    obj_to_subj = {"shee": "h", "nee": "in", "yee": ""}
    subj_to_obj = {"h": "shee", "ih": "shee", "in": "nee", "iin": "nee", "": "yee"}

    inc_swap = {
        "shintł'e": "nintł'e",
        "nintł'e": "shintł'e",
    }

    new_s04 = inc_swap.get(v.s04_incorporated, v.s04_incorporated)
    new_s05 = v.s05_direct_object
    new_s09 = v.s09_subject

    if v.s05_direct_object in obj_to_subj and v.s09_subject in subj_to_obj:
        new_s05 = subj_to_obj[v.s09_subject]
        new_s09 = obj_to_subj[v.s05_direct_object]
    elif v.s04_incorporated in inc_swap and v.s09_subject in ("in", "ih"):
        new_s09 = "ih" if v.s09_subject == "in" else "in"

    return VerbSlotVector(
        s01_preverb=v.s01_preverb,
        s02_iterative=v.s02_iterative,
        s03_distributive=v.s03_distributive,
        s04_incorporated=new_s04,
        s05_direct_object=new_s05,
        s06_deictic_subject=v.s06_deictic_subject,
        s07_qualifier=v.s07_qualifier,
        s08_mode_aspect=v.s08_mode_aspect,
        s09_subject=new_s09,
        s10_classifier=v.s10_classifier,
        s11_stem=v.s11_stem,
        english_gloss=f"[INVERTED] {v.english_gloss}",
        dialect_tag=v.dialect_tag,
        community_tag=v.community_tag,
        source_citation=v.source_citation,
        audit_status="quarantined",  # Inversions start quarantined until audited
    )


def ingest_vector(
    conn: sqlite3.Connection,
    v: VerbSlotVector,
    parent_vector_id: Optional[int] = None,
) -> Optional[int]:
    """
    Evaluates a VerbSlotVector and inserts it idempotently into verb_slot_vectors.
    Returns the vector_id (existing or newly inserted).
    """
    conn.execute("PRAGMA foreign_keys = ON;")
    res = VhitzeeGwichinEngine.evaluate_vector(v)

    cur = conn.execute(
        """
        INSERT OR IGNORE INTO verb_slot_vectors (
            parent_vector_id, surface_gwichin, english_gloss,
            s01_preverb, s02_iterative, s03_distributive, s04_incorporated,
            s05_direct_object, s06_deictic_subject, s07_qualifier,
            s08_mode_aspect, s09_subject, s10_classifier, s11_stem,
            math_formula, collisions_json,
            dialect_tag, community_tag, source_citation,
            audit_status, created_at_ak
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            parent_vector_id,
            res["surface_gwichin"],
            v.english_gloss,
            v.s01_preverb,
            v.s02_iterative,
            v.s03_distributive,
            v.s04_incorporated,
            v.s05_direct_object,
            v.s06_deictic_subject,
            v.s07_qualifier,
            v.s08_mode_aspect,
            v.s09_subject,
            v.s10_classifier,
            v.s11_stem,
            res["math_formula"],
            json.dumps(res["collisions"], ensure_ascii=False),
            v.dialect_tag,
            v.community_tag,
            v.source_citation,
            v.audit_status,
            now_ak_iso(),
        ),
    )
    conn.commit()

    if cur.rowcount > 0:
        return cur.lastrowid

    row = conn.execute(
        """
        SELECT vector_id FROM verb_slot_vectors
        WHERE surface_gwichin = ? AND dialect_tag = ?
          AND community_tag = ? AND math_formula = ?
        """,
        (res["surface_gwichin"], v.dialect_tag, v.community_tag, res["math_formula"]),
    ).fetchone()
    return row[0] if row else None
