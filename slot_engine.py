#!/usr/bin/env python3
"""
slot_engine.py — Mathematical 11-Slot Morphological & Vhitzee State Engine
Repository: https://github.com/ak-skwaa-mahawk/GWICHIN_TRANSLATOR
Isomorphic Rule Model: https://github.com/ak-skwaa-mahawk/Vhitzee

Models Western Alaskan Gwich'in (Dinjii Zhuh K'yaa / Circle dialect) verb assembly
as a deterministic 11-dimensional state vector V = [s1, s2, ..., s11] with
morphophonemic combat/collision operators for AI-assisted Rosetta Stone learning.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
import json
import sqlite3


@dataclass
class VerbSlotVector:
    """
    11-Slot Athabaskan/Gwich'in Verb Coordinate Tensor:
      Disjunct Zone (Outer Setup) : Slots 1-4
      Conjunct Zone (Inner Engine): Slots 5-10
      Core Root (Card Rank)       : Slot 11
    """
    # Disjunct Zone (Outer)
    s01_preverb: str = ""          # Direction / location (na-, ch'a-, k'aa-)
    s02_iterative: str = ""        # Repetition / reversal (naa-, ne-)
    s03_distributive: str = ""     # Plural spread (daa-, go-)
    s04_incorporated: str = ""     # Incorporated body part / target (shintł'e-, nintł'e-)

    # Conjunct Zone (Inner)
    s05_direct_object: str = ""    # Defending Target (shee-, nee-, yee-, goovee-)
    s06_deictic_subject: str = ""  # 3rd Plural / Areal Actor (gi-, gwi-)
    s07_qualifier: str = ""        # Thematic / State Marker (t'in-, t'ii-)
    s08_mode_aspect: str = ""      # Trump Suit: Mode/Tense (i- perfective, haa- future, Ø)
    s09_subject: str = ""          # Attacking Actor (h-/ih- I, in-/iin- you, Ø 3rd)
    s10_classifier: str = ""       # Voice Gatekeeper (Ø, ł-, d-, l-)

    # Core Stem
    s11_stem: str = ""             # Physical Action / Classificatory Shape (-dhan, -'ąįį, -tsuu)

    # Provenance & Dialect Metadata (matches GWICHIN_TRANSLATOR schema)
    english_gloss: str = ""
    dialect_tag: str = "AK_Western"
    community_tag: str = "Circle_99733"
    source_citation: str = "Katherine Peter (1979) / GSCI Alaska"
    audit_status: str = "audited"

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
    """
    Executes mathematical state transitions over VerbSlotVectors:
      - Combat Collision Operator C(S09, S10, S11): Computes consonant devoicing
        when an attacking 1st-person (-h-) strikes a voiced stem initial.
      - Vector Inversion Operator T(V): Swaps Attacker (S09) and Defender (S04/S05)
        to teach directional symmetry in a Rosetta Stone UI.
    """

    DEVOICING_RULES: Dict[str, str] = {
        "dh": "th",  # voiced dental fricative -> unvoiced dental fricative
        "zh": "sh",  # voiced postalveolar -> unvoiced postalveolar
        "gh": "kh",  # voiced velar -> unvoiced velar
        "z": "s",    # voiced alveolar -> unvoiced alveolar
        "v": "f",
    }

    # Classificatory handling stems (Slot 11 physical geometry)
    CLASSIFICATORY_STEMS: Dict[str, str] = {
        "compact_solid": "'ąįį",   # axe, rock, cup, book
        "flat_fabric": "tsuu",     # blanket, shirt, paper, hide
        "stick_rigid": "tąįį",     # paddle, rifle, pole, pencil
        "liquid_open": "kąįį",     # bowl of soup, open bucket of water
        "granular_mass": "jyaa",   # berries, sand, flour, loose small items
    }

    @classmethod
    def evaluate_vector(cls, v: VerbSlotVector) -> Dict:
        """
        Evaluates V = Disjunct(S01..S04) # Conjunct(S05..S10) + Stem(S11)
        and returns the surface Gwich'in form, mathematical formula, and
        Vhitzee state-transition breakdown.
        """
        stem = v.s11_stem
        collision_log: List[str] = []

        # Collision Check: Attacking 1st-person (-h- / -ih-) vs. Voiced Stem
        if v.s09_subject.endswith("h") and v.s10_classifier == "":
            for voiced, unvoiced in sorted(cls.DEVOICING_RULES.items(), key=lambda x: -len(x[0])):
                if stem.startswith(voiced):
                    stem = unvoiced + stem[len(voiced):]
                    collision_log.append(
                        f"COMBAT_DEVOICE: Attack S09('{v.s09_subject}') strikes "
                        f"Stem S11('{v.s11_stem}') -> '{voiced}' shifts to '{unvoiced}' ({stem})"
                    )
                    break

        disjunct = f"{v.s01_preverb}{v.s02_iterative}{v.s03_distributive}{v.s04_incorporated}"
        conjunct = (
            f"{v.s05_direct_object}{v.s06_deictic_subject}{v.s07_qualifier}"
            f"{v.s08_mode_aspect}{v.s09_subject}{v.s10_classifier}"
        )
        surface_word = f"{disjunct}{conjunct}{stem}"

        active_terms = [
            f"{slot}({val})" for slot, val in v.to_slot_dict().items() if val
        ]
        formula_str = " ⊕ ".join(active_terms) + f" => {surface_word}"

        return {
            "surface_gwichin": surface_word,
            "english_gloss": v.english_gloss,
            "math_formula": formula_str,
            "zones": {
                "disjunct_outer": disjunct or "Ø",
                "conjunct_inner": conjunct or "Ø",
                "resolved_stem": stem,
            },
            "vhitzee_mapping": {
                "attacker_S09": v.s09_subject or "3SG(Ø)",
                "defender_target": v.s04_incorporated or v.s05_direct_object or "3SG_INAN(Ø)",
                "trump_mode_S08": v.s08_mode_aspect or "IMPF(Ø)",
                "card_rank_S11": v.s11_stem,
            },
            "collisions": collision_log,
            "provenance": {
                "dialect": v.dialect_tag,
                "community": v.community_tag,
                "source": v.source_citation,
                "status": v.audit_status,
            },
        }

    @classmethod
    def export_rosetta_lesson_json(cls, vectors: List[VerbSlotVector]) -> str:
        """
        Exports evaluated vectors as a structured JSON payload ready for
        a Rosetta Stone-style interactive web/mobile frontend or RAG prompt.
        """
        payload = [cls.evaluate_vector(v) for v in vectors]
        return json.dumps(payload, indent=2, ensure_ascii=False)


def seed_circle_examples() -> List[VerbSlotVector]:
    """Verified Western Alaskan Gwich'in paradigms for teaching & testing."""
    return [
        VerbSlotVector(
            s05_direct_object="yee",
            s07_qualifier="t'in",
            s11_stem="dhan",
            english_gloss="she loves him / he loves her",
        ),
        VerbSlotVector(
            s05_direct_object="nee",
            s07_qualifier="t'ii",
            s09_subject="h",
            s11_stem="dhan",
            english_gloss="I love you",
        ),
        VerbSlotVector(
            s05_direct_object="shee",
            s07_qualifier="t'iin",
            s11_stem="dhan",
            english_gloss="you love me",
        ),
        VerbSlotVector(
            s04_incorporated="shintł'e",
            s08_mode_aspect="i",
            s09_subject="in",
            s11_stem="'ąįį",
            english_gloss="you handed [a solid compact object] to me",
        ),
        VerbSlotVector(
            s04_incorporated="nintł'e",
            s08_mode_aspect="i",
            s09_subject="ih",
            s11_stem="'ąįį",
            english_gloss="I handed [a solid compact object] to you",
        ),
        VerbSlotVector(
            s04_incorporated="shintł'e",
            s08_mode_aspect="i",
            s09_subject="in",
            s11_stem="tsuu",
            english_gloss="you handed [a flat cloth/blanket] to me",
        ),
    ]


if __name__ == "__main__":
    print(VhitzeeGwichinEngine.export_rosetta_lesson_json(seed_circle_examples()))
