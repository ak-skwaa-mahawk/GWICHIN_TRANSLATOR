#!/usr/bin/env python3
"""
slot_engine.py — Mathematical 11-Slot Morphological & Vhitzee State Engine
Repository: https://github.com
Isomorphic Rule Model: https://github.com

Upgrades:
  1. First-class classificatory `stem_class` metadata (without bloating S01..S11).
  2. S10 Classifier Engine (`Ø`, `ł`, `l`, `d`) with fricative devoicing and Athabaskan D-effect fusion.
  3. S08-S11 Mode/Aspect Stem Allomorph validation (`IMPF`, `PERF`, `FUT_OPT`), flagging mismatches into quarantine.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo
import json
import sqlite3

AK_TZ = ZoneInfo("America/Anchorage")


@dataclass
class VerbSlotVector:
    # Disjunct Zone (Outer Setup: S01-S04)
    s01_preverb: str = ""
    s02_iterative: str = ""
    s03_distributive: str = ""
    s04_incorporated: str = ""

    # Conjunct Zone (Inner Engine: S05-S10)
    s05_direct_object: str = ""
    s06_deictic_subject: str = ""
    s07_qualifier: str = ""
    s08_mode_aspect: str = ""
    s09_subject: str = ""
    s10_classifier: str = ""  # "", "ł", "l", "d"

    # Core Stem (S11)
    s11_stem: str = ""

    # First-Class Linguistic Metadata (Non-slot coordinates)
    root_id: Optional[str] = None          # e.g., "HANDLE_COMPACT", "AFFECTION_DHAN"
    stem_class: Optional[str] = None       # e.g., "compact_solid", "flat_flexible", "stick_rigid"
    mode_aspect_tag: str = "IMPF"          # "IMPF", "PERF", "FUT_OPT"

    # Provenance, Lineage & Audit State (Quarantined by default)
    english_gloss: str = ""
    dialect_tag: str = "AK_Western"
    community_tag: str = "Circle_99733"
    source_citation: str = "Unverified / Needs Audit"
    audio_file_path: Optional[str] = None
    audit_status: str = "quarantined"
    parent_vector_id: Optional[int] = None

    def to_slot_dict(self) -> Dict[str, str]:
        return {
            "S01_Preverb": self.s01_preverb,
            "S02_Iterative": self.s02_iterative,
            "S03_Distributive": self.s03_distributive,
            "S04_Incorporated": self.s04_incorporated,
            "S05_DirectObject": self.s05_direct_object,
            "S06_DeicticSubject": self.s06_deictic_subject,
            "S07_Qualifier": self.s07_qualifier,
            "S08_ModeAspect": self.s08_mode_aspect,
            "S09_Subject": self.s09_subject,
            "S10_Classifier": self.s10_classifier,
            "S11_VerbStem": self.s11_stem,
        }


class VhitzeeGwichinEngine:
    # Voiced -> Unvoiced fricative shifts triggered by S09 (-h-) or S10 (ł-)
    DEVOICING_RULES: Dict[str, str] = {
        "dh": "th",
        "zh": "sh",
        "gh": "kh",
        "z": "s",
        "v": "f",
    }

    # Athabaskan D-Effect: S10 ('d-') fusing with S11 stem-initial consonants
    D_EFFECT_FUSION: Dict[str, str] = {
        "'": "t'",     # d + glottal stop -> ejective t'
        "dh": "ddh",  # d + voiced dental fricative -> affricate/geminate ddh
        "zh": "j",    # d + voiced postalveolar -> affricate j
        "z": "dz",    # d + voiced alveolar -> affricate dz
        "gh": "g",    # d + voiced velar fricative -> stop g
        "l": "dl",    # d + lateral -> lateral affricate dl
    }

    # S10 Voice / Valence Classifier Registry
    CLASSIFIER_SPECS: Dict[str, Dict[str, str]] = {
        "": {"valence": "baseline_active", "surface_prefix": ""},
        "ł": {"valence": "causative_transitive", "surface_prefix": "ł"},
        "l": {"valence": "middle_detransitive", "surface_prefix": "l"},
        "d": {"valence": "passive_reflexive", "surface_prefix": ""},  # absorbed via D-effect or d-
    }

    # Classificatory Handling Roots & Mode Allomorphs (S08 <-> S11 coupling)
    STEM_ALLOMORPHS: Dict[str, Dict[str, str]] = {
        "HANDLE_COMPACT": {
            "stem_class": "compact_solid",
            "IMPF": "'ąįį",
            "PERF": "'ąįį",
            "FUT_OPT": "'aa",
        },
        "HANDLE_FLAT_FLEXIBLE": {
            "stem_class": "flat_flexible",
            "IMPF": "tsuu",
            "PERF": "tsuu",
            "FUT_OPT": "tsuh",
        },
        "HANDLE_STICK_RIGID": {
            "stem_class": "stick_rigid",
            "IMPF": "tąįį",
            "PERF": "tąįį",
            "FUT_OPT": "taa",
        },
        "HANDLE_OPEN_CONTAINER": {
            "stem_class": "open_container",
            "IMPF": "kąįį",
            "PERF": "kąįį",
            "FUT_OPT": "kaa",
        },
        "HANDLE_GRANULAR_MASS": {
            "stem_class": "granular_mass",
            "IMPF": "jyaa",
            "PERF": "jyaa",
            "FUT_OPT": "jyah",
        },
        "HANDLE_PLURAL_ROPE": {
            "stem_class": "plural_rope",
            "IMPF": "laa",
            "PERF": "laa",
            "FUT_OPT": "lah",
        },
        "HANDLE_ANIMATE": {
            "stem_class": "animate",
            "IMPF": "tįį",
            "PERF": "tįį",
            "FUT_OPT": "tee",
        },
        "AFFECTION_DHAN": {
            "stem_class": "stative_affection",
            "IMPF": "dhan",
            "PERF": "dhan",
            "FUT_OPT": "dhan",
        },
    }

    INCORPORATED_INVERSION: Dict[str, str] = {
        "shintł'e": "nintł'e",
        "nintł'e": "shintł'e",
    }

    SUBJECT_INVERSION: Dict[str, str] = {
        "in": "ih",
        "ih": "in",
        "iin": "h",
        "h": "iin",
    }

    OBJECT_INVERSION: Dict[str, str] = {
        "shee": "nee",
        "nee": "shee",
    }

    @classmethod
    def _apply_devoicing(cls, stem: str, trigger_label: str, log: List[str]) -> str:
        for voiced, unvoiced in sorted(cls.DEVOICING_RULES.items(), key=lambda x: -len(x[0])):
            if stem.startswith(voiced):
                resolved = unvoiced + stem[len(voiced):]
                log.append(
                    f"DEVOICE[{trigger_label}]: '{voiced}' -> '{unvoiced}' ({stem} => {resolved})"
                )
                return resolved
        return stem

    @classmethod
    def resolve_s10_s11(cls, v: VerbSlotVector) -> Tuple[str, str, List[str]]:
        """
        Resolves S10 Classifier (Ø, ł, l, d) + S09 Subject + S11 Stem collisions.
        Returns (resolved_s10_prefix, resolved_s11_stem, collision_log).
        """
        clf = v.s10_classifier
        stem = v.s11_stem
        log: List[str] = []

        if clf not in cls.CLASSIFIER_SPECS:
            raise ValueError(f"Invalid S10 classifier '{clf}'. Must be one of {list(cls.CLASSIFIER_SPECS.keys())}")

        # 1. Causative 'ł-' classifier triggers fricative devoicing on voiced stems
        if clf == "ł":
            stem = cls._apply_devoicing(stem, "S10_Classifier:ł", log)
            return "ł", stem, log

        # 2. Passive/Middle 'd-' classifier triggers Athabaskan D-effect fusion
        if clf == "d":
            fused = False
            for initial, replacement in sorted(cls.D_EFFECT_FUSION.items(), key=lambda x: -len(x[0])):
                if stem.startswith(initial):
                    resolved = replacement + stem[len(initial):]
                    log.append(
                        f"D_EFFECT[S10:d + S11:{stem}]: 'd' + '{initial}' -> '{replacement}' ({resolved})"
                    )
                    stem = resolved
                    fused = True
                    break
            return ("" if fused else "d"), stem, log

        # 3. Middle 'l-' classifier surfaces cleanly before stem
        if clf == "l":
            return "l", stem, log

        # 4. Zero classifier ('') allows 1st-person S09 (-h- / -ih-) to devoice voiced stems
        if clf == "" and v.s09_subject.endswith("h"):
            stem = cls._apply_devoicing(stem, f"S09_Subject:{v.s09_subject}", log)

        return "", stem, log

    @classmethod
    def validate_s08_s11_cooccurrence(cls, v: VerbSlotVector) -> List[str]:
        """
        Checks S08 Mode/Aspect prefix and `mode_aspect_tag` against known
        STEM_ALLOMORPHS for `root_id`. Returns list of validation warnings.
        """
        warnings: List[str] = []

        # Prefix vs. mode_aspect_tag sanity check
        if v.s08_mode_aspect == "haa" and v.mode_aspect_tag != "FUT_OPT":
            warnings.append(
                f"MODE_MISMATCH: S08 prefix 'haa-' requires mode_aspect_tag='FUT_OPT', got '{v.mode_aspect_tag}'."
            )

        # Root allomorph check
        if v.root_id and v.root_id in cls.STEM_ALLOMORPHS:
            paradigm = cls.STEM_ALLOMORPHS[v.root_id]
            expected_stem = paradigm.get(v.mode_aspect_tag)
            if expected_stem and v.s11_stem != expected_stem:
                warnings.append(
                    f"ALLOMORPH_MISMATCH: Root '{v.root_id}' in mode '{v.mode_aspect_tag}' "
                    f"expects S11='{expected_stem}', got '{v.s11_stem}'."
                )
            expected_class = paradigm.get("stem_class")
            if expected_class and v.stem_class and v.stem_class != expected_class:
                warnings.append(
                    f"CLASS_MISMATCH: Root '{v.root_id}' expects stem_class='{expected_class}', got '{v.stem_class}'."
                )

        return warnings

    @classmethod
    def evaluate_vector(cls, v: VerbSlotVector) -> Dict:
        resolved_clf, resolved_stem, collision_log = cls.resolve_s10_s11(v)
        validation_warnings = cls.validate_s08_s11_cooccurrence(v)

        # Auto-quarantine if S08-S11 co-occurrence raises a mismatch warning
        effective_status = "quarantined" if validation_warnings else v.audit_status

        disjunct = f"{v.s01_preverb}{v.s02_iterative}{v.s03_distributive}{v.s04_incorporated}"
        conjunct = (
            f"{v.s05_direct_object}{v.s06_deictic_subject}{v.s07_qualifier}"
            f"{v.s08_mode_aspect}{v.s09_subject}{resolved_clf}"
        )
        surface_word = f"{disjunct}{conjunct}{resolved_stem}"

        active_terms = [f"{slot}({val})" for slot, val in v.to_slot_dict().items() if val]
        formula_str = " ⊕ ".join(active_terms) + f" => {surface_word}"

        # Infer stem_class from root_id if not explicitly set
        inferred_class = v.stem_class
        if not inferred_class and v.root_id in cls.STEM_ALLOMORPHS:
            inferred_class = cls.STEM_ALLOMORPHS[v.root_id]["stem_class"]

        return {
            "surface_gwichin": surface_word,
            "english_gloss": v.english_gloss,
            "math_formula": formula_str,
            "collisions": collision_log,
            "validation_warnings": validation_warnings,
            "semantics": {
                "root_id": v.root_id,
                "stem_class": inferred_class,
                "mode_aspect_tag": v.mode_aspect_tag,
                "classifier_valence": cls.CLASSIFIER_SPECS[v.s10_classifier]["valence"],
            },
            "zones": {
                "disjunct_outer": disjunct or "Ø",
                "conjunct_inner": conjunct or "Ø",
                "resolved_stem": resolved_stem,
            },
            "vhitzee_mapping": {
                "attacker_S09": v.s09_subject or "3SG(Ø)",
                "defender_target": v.s04_incorporated or v.s05_direct_object or "3SG_INAN(Ø)",
                "trump_mode_S08": f"{v.mode_aspect_tag}({v.s08_mode_aspect or 'Ø'})",
                "card_rank_S11": f"{v.s11_stem} [{inferred_class or 'unclassified'}]",
            },
            "provenance": {
                "dialect": v.dialect_tag,
                "community": v.community_tag,
                "source": v.source_citation,
                "status": effective_status,
                "parent_vector_id": v.parent_vector_id,
            },
        }

    @classmethod
    def invert_vector(
        cls,
        v: VerbSlotVector,
        parent_id: Optional[int] = None,
        new_gloss: Optional[str] = None,
    ) -> VerbSlotVector:
        new_s04 = cls.INCORPORATED_INVERSION.get(v.s04_incorporated, v.s04_incorporated)
        new_s05 = cls.OBJECT_INVERSION.get(v.s05_direct_object, v.s05_direct_object)
        new_s09 = cls.SUBJECT_INVERSION.get(v.s09_subject, v.s09_subject)

        new_s07 = v.s07_qualifier
        if v.s07_qualifier == "t'iin" and new_s09 == "h":
            new_s07 = "t'ii"
        elif v.s07_qualifier == "t'ii" and v.s09_subject == "h":
            new_s07 = "t'iin"
            new_s09 = ""

        return replace(
            v,
            s04_incorporated=new_s04,
            s05_direct_object=new_s05,
            s07_qualifier=new_s07,
            s09_subject=new_s09,
            english_gloss=new_gloss or f"[INVERTED] {v.english_gloss}",
            source_citation=f"Derived via T(V) from vector_id={parent_id or 'memory'}",
            audit_status="quarantined",
            parent_vector_id=parent_id,
        )


def ingest_vectors(conn: sqlite3.Connection, vectors: List[VerbSlotVector]) -> List[int]:
    inserted_ids: List[int] = []
    now_ak = datetime.now(AK_TZ).isoformat()

    sql = """
    INSERT INTO verb_slot_vectors (
        parent_vector_id, surface_gwichin, english_gloss,
        s01_preverb, s02_iterative, s03_distributive, s04_incorporated,
        s05_direct_object, s06_deictic_subject, s07_qualifier,
        s08_mode_aspect, s09_subject, s10_classifier, s11_stem,
        math_formula, collisions_json, dialect_tag, community_tag,
        source_citation, audio_file_path, audit_status, created_at_ak,
        root_id, stem_class, mode_aspect_tag, validation_warnings_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(surface_gwichin, dialect_tag, community_tag, math_formula)
    DO UPDATE SET
        english_gloss = excluded.english_gloss,
        collisions_json = excluded.collisions_json,
        validation_warnings_json = excluded.validation_warnings_json,
        root_id = COALESCE(excluded.root_id, verb_slot_vectors.root_id),
        stem_class = COALESCE(excluded.stem_class, verb_slot_vectors.stem_class),
        mode_aspect_tag = excluded.mode_aspect_tag,
        source_citation = excluded.source_citation,
        audio_file_path = COALESCE(excluded.audio_file_path, verb_slot_vectors.audio_file_path),
        parent_vector_id = COALESCE(excluded.parent_vector_id, verb_slot_vectors.parent_vector_id)
    RETURNING vector_id;
    """

    with conn:
        for v in vectors:
            ev = VhitzeeGwichinEngine.evaluate_vector(v)
            row = conn.execute(
                sql,
                (
                    v.parent_vector_id,
                    ev["surface_gwichin"],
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
                    ev["math_formula"],
                    json.dumps(ev["collisions"], ensure_ascii=False),
                    v.dialect_tag,
                    v.community_tag,
                    v.source_citation,
                    v.audio_file_path,
                    ev["provenance"]["status"],
                    now_ak,
                    ev["semantics"]["root_id"],
                    ev["semantics"]["stem_class"],
                    ev["semantics"]["mode_aspect_tag"],
                    json.dumps(ev["validation_warnings"], ensure_ascii=False),
                ),
            ).fetchone()
            if row:
                inserted_ids.append(row[0])

    return inserted_ids


def seed_circle_examples() -> List[VerbSlotVector]:
    """Audited Circle / Western Alaskan seed vectors across affection and classificatory handling."""
    return [
        VerbSlotVector(
            s05_direct_object="yee",
            s07_qualifier="t'in",
            s11_stem="dhan",
            root_id="AFFECTION_DHAN",
            stem_class="stative_affection",
            mode_aspect_tag="IMPF",
            english_gloss="she loves him / he loves her",
            source_citation="Katherine Peter (1979) Gwich'in Junior Dictionary",
            audit_status="audited",
        ),
        VerbSlotVector(
            s05_direct_object="shee",
            s07_qualifier="t'iin",
            s11_stem="dhan",
            root_id="AFFECTION_DHAN",
            stem_class="stative_affection",
            mode_aspect_tag="IMPF",
            english_gloss="you love me",
            source_citation="Katherine Peter (1979) / GSCI Alaska",
            audit_status="audited",
        ),
        VerbSlotVector(
            s04_incorporated="shintł'e",
            s08_mode_aspect="i",
            s09_subject="in",
            s11_stem="'ąįį",
            root_id="HANDLE_COMPACT",
            stem_class="compact_solid",
            mode_aspect_tag="PERF",
            english_gloss="you handed [a solid compact object, e.g., axe] to me",
            source_citation="GSCI Alaskan Gwich'in Living Dictionary",
            audit_status="audited",
        ),
        VerbSlotVector(
            s04_incorporated="shintł'e",
            s08_mode_aspect="i",
            s09_subject="in",
            s11_stem="tsuu",
            root_id="HANDLE_FLAT_FLEXIBLE",
            stem_class="flat_flexible",
            mode_aspect_tag="PERF",
            english_gloss="you handed [a flat cloth/blanket] to me",
            source_citation="GSCI Alaskan Gwich'in Living Dictionary",
            audit_status="audited",
        ),
        VerbSlotVector(
            s04_incorporated="shintł'e",
            s08_mode_aspect="i",
            s09_subject="in",
            s11_stem="tąįį",
            root_id="HANDLE_STICK_RIGID",
            stem_class="stick_rigid",
            mode_aspect_tag="PERF",
            english_gloss="you handed [a long rigid stick/paddle] to me",
            source_citation="GSCI Alaskan Gwich'in Living Dictionary",
            audit_status="audited",
        ),
    ]
