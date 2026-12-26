#!/usr/bin/env python3
"""
fpt_bridge.py — d=3 Weyl-Shift & ISST Coherence Bridge for GWICHIN_TRANSLATOR
Connects Feedback Processor Theory (FPT) d=3 operator algebra & ISST coherence gating
with the 11-slot Gwich'in morphological state vector (slot_engine.py).
"""

import math
from typing import Dict, List
from slot_engine import VerbSlotVector, VhitzeeGwichinEngine


# Z_3 cyclic person-state mapping (matches d=3 Weyl shift X_3)
PERSON_Z3_INDEX: Dict[str, int] = {
    "1SG": 0,  # h / ih / shee / shintł'e
    "2SG": 1,  # in / iin / nee / nintł'e
    "3SG": 2,  # Ø / yee / yintł'ee
}


def detect_actor_z3(v: VerbSlotVector) -> int:
    """Maps S09 Subject onto Z_3 = {0: 1SG, 1: 2SG, 2: 3SG}."""
    if v.s09_subject in {"h", "ih"}:
        return 0
    if v.s09_subject in {"in", "iin"}:
        return 1
    return 2


def detect_target_z3(v: VerbSlotVector) -> int:
    """Maps S04/S05 Target onto Z_3 = {0: 1SG, 1: 2SG, 2: 3SG}."""
    target = v.s04_incorporated or v.s05_direct_object
    if target.startswith(("shee", "shintł'e")):
        return 0
    if target.startswith(("nee", "nintł'e")):
        return 1
    return 2


def weyl_x3_shift(z3_state: int, step: int = 1) -> int:
    """Applies single-qutrit cyclic shift X_3^step over Z_3."""
    return (z3_state + step) % 3


def compute_isst_coherence(v: VerbSlotVector) -> Dict:
    """
    Evaluates Inverse-Square Scrape Theory (ISST) morphological coherence:
      S = (C * E_0) / (r^2 * (1 + alpha * H))
    where:
      - C (coherence) = 1.0 if S08-S11 allomorphs align and provenance exists, else degraded
      - H (entropy)   = normalized mismatch / uncertainty penalty
      - r (semantic distance) = 1.0 for direct audited root, 2.0 for derived/unverified
    """
    ev = VhitzeeGwichinEngine.evaluate_vector(v)
    warnings: List[str] = ev["validation_warnings"]
    has_provenance = bool(v.source_citation and "Unverified" not in v.source_citation)

    coherence = 1.0 if (not warnings and has_provenance) else 0.35
    entropy = 0.05 + (0.65 * len(warnings)) + (0.0 if has_provenance else 0.50)
    radius = 1.0 if v.audit_status == "audited" else 1.5

    e0 = 1.0
    alpha = 1.0
    rho_threshold = 0.40

    intensity_s = (coherence * e0) / ((radius ** 2) * (1.0 + alpha * entropy))
    gate_pass = intensity_s > rho_threshold

    actor_z3 = detect_actor_z3(v)
    target_z3 = detect_target_z3(v)

    return {
        "surface_gwichin": ev["surface_gwichin"],
        "z3_coordinates": {
            "actor_z3": actor_z3,
            "target_z3": target_z3,
            "dual_swap": (target_z3, actor_z3),
            "x3_next_actor": weyl_x3_shift(actor_z3, step=1),
        },
        "isst_gate": {
            "coherence_C": round(coherence, 4),
            "entropy_H": round(entropy, 4),
            "radius_r": radius,
            "intensity_S": round(intensity_s, 4),
            "threshold_rho": rho_threshold,
            "gate_pass": gate_pass,
            "recommended_status": "audited" if gate_pass else "quarantined",
        },
        "math_formula": ev["math_formula"],
    }


if __name__ == "__main__":
    from slot_engine import seed_circle_examples

    for vec in seed_circle_examples():
        report = compute_isst_coherence(vec)
        print(
            f"{report['surface_gwichin']:18} | Z3={report['z3_coordinates']['actor_z3']}->"
            f"{report['z3_coordinates']['target_z3']} | S={report['isst_gate']['intensity_S']:.4f} "
            f"(pass={report['isst_gate']['gate_pass']})"
        )
