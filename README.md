

GWICHIN_TRANSLATOR

Provenance-first lexical database and 11-slot mathematical morphology engine for Dinjii Zhuh K'yaa (Western Alaskan Gwich'in — Circle / Yukon Flats dialect).
Built by Two Mile Solutions LLC to prevent AI hallucinations in Indigenous language tools by anchoring every word, sentence, and verb conjugation to auditable archival sources and deterministic morphological math.

Core Design Philosophy

1. Provenance Before Generation (quarantined → audited): Every ingested dictionary entry, treebank sentence, and derived verb inversion defaults to quarantined until human-verified against primary sources (such as Katherine Peter's 1979 Gwich'in Junior Dictionary, GSCI Alaskan Gwich'in resources, UD_Gwichin-TueCL, and UAF Alaska Native Language Archive recordings).
2. Deterministic 11-Slot Verb Tensor (S01..S11): Polysynthetic Gwich'in verbs are modeled as an 11-dimensional coordinate vector separated into an outer Disjunct Zone (S01–S04), an inner Conjunct Zone (S05–S10), and a core Verb Stem (S11).
3. Isomorphic State-Transition Logic (Vhitzee): Directional subject/object inversions (T(V)) and morphophonemic sound collisions (C(S09, S10, S11)) follow tactical attack-and-defend state transitions—allowing modern AI tutors and Rosetta Stone-style learning apps to explain why a word changes rather than guessing forms.

Repository Structure


File	Purpose
schema.sql
	Core SQLite + FTS5 schema for lexicon entries, syntactic examples, diacritic normalization, and verification statuses.
schema_slots.sql
	SQLite extension defining verb_slot_vectors with S01–S11 columns, math_formula, collisions_json, parent_vector_id lineage, and Alaska ISO timestamps.
slot_engine.py
	Python engine implementing VerbSlotVector, VhitzeeGwichinEngine (devoicing collisions & directional inversions), and idempotent SQLite ingest_vectors().
workbench.py
	Human-in-the-loop CLI workbench for inspecting stats, auditing OCR/diacritic flags, searching FTS5 + vectors, seeding Circle paradigms, and promoting quarantined vectors.
ingest_audit.py
	PDF/dictionary ingestion pipeline with diacritic corruption checks routing flagged rows to audit_queue.csv.
ingest_conllu.py
	Universal Dependencies (UD_Gwichin-TueCL) CoNLL-U treebank importer storing UPOS/morphological metadata.
audit_queue.csv
	Staging log for flagged dictionary lines requiring manual visual verification.


Mathematical Model: The 11-Slot Grid

A Gwich'in verb evaluates left-to-right across two phonological zones separated by the disjunct boundary (#):
\(\text{Verb}=\underbrace{(S_{01}\oplus S_{02}\oplus S_{03}\oplus S_{04})}_{\text{Disjunct\ Zone\ (Outer\ Setup)}}\;\#\;\underbrace{(S_{05}\oplus S_{06}\oplus S_{07}\oplus S_{08}\oplus S_{09}\oplus S_{10})}_{\text{Conjunct\ Zone\ (Inner\ Engine)}}\oplus \underbrace{S_{11}}_{\text{Core\ Stem}}\)

Example: Directional Inversion & Consonant Devoicing (-dhan — to love/care for)

• 3SG → 3SG (yeet'indhan — "she loves him"):
S05_DirectObject(yee) ⊕ S07_Qualifier(t'in) ⊕ S11_VerbStem(dhan) => yeet'indhan
• 1SG → 2SG (neet'ihthan — "I love you"):
S05_DirectObject(nee) ⊕ S07_Qualifier(t'ii) ⊕ S09_Subject(h) ⊕ S11_VerbStem(dhan) => neet'ihthan
Collision Rule: Attacking 1st-person -h- (S09) strikes voiced dh- (S11), deterministically devoicing it to th- (-than).

Quickstart & CLI Usage


1. Initialize the SQLite Database

bash
sqlite3 gwichin_lexicon.sqlite < schema.sql
sqlite3 gwichin_lexicon.sqlite < schema_slots.sql
Use code with caution.

2. Seed Circle (AK_Western) Verb Vectors & Generate T(V) Inversions

bash
python3 workbench.py seed-vectors --with-inversions
Use code with caution.

3. Review & Audit Quarantined Vectors

bash
python3 workbench.py stats
python3 workbench.py audit-vectors --community Circle_99733
Use code with caution.

4. Search Audited Lexicon, Examples & Mathematical Formulas

bash
python3 workbench.py search "love"
python3 workbench.py search "hand" --show-syntax
Use code with caution.

Dialect & Community Provenance

• Primary Dialect Tag: AK_Western (Western Alaskan Gwich'in / Dinjii Zhuh K'yaa)
• Community Anchor: Circle_99733 (Danzhit Hanlįį) and Yukon Flats (Gwichyaa)
• License & Stewardship: Code is open-source for educational and language-revitalization tooling; underlying dictionary entries, Elder audio recordings, and oral histories remain the cultural and intellectual heritage of the Gwich'in Nation and their respective archival repositories.
