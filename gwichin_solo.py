#!/usr/bin/env python3
"""
English-Forgetter Solo Practice Helper for Gwich'in.
Verb-first / event-first prompts so you can talk to yourself out loud
without translating from English noun-heavy sentences.
"""
import random
import sys

# Seeded from the uploaded dictionary introduction & GSCI chart notes.
# Add your own by-ear lines here as you practice.
PROMPTS = [
    {
        "mode": "stative",
        "cue": "[something is red]",
        "stem": "-teik",
        "surface": "daateik",
        "english": "it is red",
        "note": "Verb form, not a standalone adjective.",
    },
    {
        "mode": "stative",
        "cue": "[something is little]",
        "stem": "-tsal",
        "surface": "natsal / jidii tsal",
        "english": "it is little / something little",
        "note": "Modifies nouns by following them, or stands as a neuter verb.",
    },
    {
        "mode": "action_person",
        "cue": "[a person swimming along]",
        "stem": "-vyàa",
        "surface": "ivyaa",
        "english": "he/she is swimming (along)",
        "note": "Progressive stem; distinct from a fish swimming.",
    },
    {
        "mode": "action_person",
        "cue": "[moving/swimming around]",
        "stem": "-vik",
        "surface": "neehiivik",
        "english": "he/she is swimming around",
        "note": "Perambulative aspectual variant.",
    },
    {
        "mode": "relational",
        "cue": "[being acquainted / knowing]",
        "stem": "-ndaii",
        "surface": "yaandaii",
        "english": "he/she is acquainted with her/him",
        "note": "Core verb carries both participants.",
    },
    {
        "mode": "possessed_tone",
        "cue": "[his knife — watch low tone]",
        "stem": "srìi",
        "surface": "vizrìi'",
        "english": "his knife",
        "note": "Possessed low tone shifts after the second set of consonants.",
    },
]

def run_session(count: int = 4) -> None:
    deck = PROMPTS[:]
    random.shuffle(deck)
    print("\n=== Gwich'in Solo Mode (No English Translation First) ===")
    print("Breathe, look at the room/situation, and say it out loud.\n")

    for i, item in enumerate(deck[:count], 1):
        print(f"[{i}/{min(count, len(deck))}] MODE: {item['mode']}")
        print(f"  SITUATION : {item['cue']}")
        print(f"  STEM HINT : {item['stem']}")
        input("  -> Speak it out loud first, then press Enter to check...")
        print(f"  FORM      : {item['surface']}")
        print(f"  GLOSS     : {item['english']}")
        print(f"  NOTE      : {item['note']}\n")

    print("Done. Keep what came naturally by ear; drop the English wording.\n")

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    run_session(n)
