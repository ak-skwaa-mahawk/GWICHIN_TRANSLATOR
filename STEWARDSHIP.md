Cultural Stewardship & Indigenous Data Sovereignty (STEWARDSHIP.md)

Repository: ak-skwaa-mahawk/GWICHIN_TRANSLATOR
Steward / Maintainer: Two Mile Solutions LLC (Anchorage & Circle, Alaska)
Primary Language Anchor: Dinjii Zhuh K'yaa (Western Alaskan Gwich'in — Danzhit Hanlįį / Circle & Gwichyaa / Yukon Flats)

1. Core Principle: Language Is Living Heritage, Not Training Scrap

The software engine in this repository is open-source so educators, linguists, and Indigenous communities can inspect and adapt deterministic morphological tooling. However, the Gwich'in language itself is not public-domain training fodder.
All lexical entries, verb paradigms, phonetic transcriptions, Elder recordings, and oral narratives referenced or processed by this repository remain the collective cultural and intellectual heritage of the Gwich'in Nation, the families and speakers who shared them, and the tribal and archival institutions entrusted with their care.

2. Alignment with CARE Principles for Indigenous Data Governance

This project enforces the CARE Principles (Collective Benefit, Authority to Control, Responsibility, Ethics) directly inside its database and application architecture:
• Collective Benefit: Tooling is built for Gwich'in language revitalization, intergenerational learning, and educational accuracy—never for proprietary enclosure of Gwich'in vocabulary.
• Authority to Control (quarantined → audited): No machine-generated conjugation, OCR import, or external scrape is treated as canonical by default. Every record enters as quarantined and requires explicit human audit tied to verified archival or community provenance (source_doc, page_num, dialect_tag, community_tag).
• Responsibility & Anti-Hallucination: Neural language models frequently fabricate fluent-looking but grammatically broken Indigenous words. By locking verb synthesis behind deterministic 11-slot math (slot_engine.py) and compliance gates (constitution_gate.py), this system prevents synthetic distortion of Dinjii Zhuh K'yaa.
• Ethics & Attribution: Every entry preserves explicit lineage back to the Elders, educators, and linguists whose work made documentation possible.

3. Primary Archival & Community Sources

Users and contributors importing data into local SQLite instances must preserve full citation metadata for all primary sources, including:
• Katherine Peter (1979): Dinjii zhuh ginjik nagwan tr'iltsaii: Gwich'in Junior Dictionary (National Bilingual Materials Development Center / UAF).
• Gwich'in Social & Cultural Institute (GSCI) & Alaskan Gwich'in Language Resources: Western and Eastern Gwich'in topical dictionaries, living dictionaries, and speaker recordings.
• University of Alaska Fairbanks — Alaska Native Language Archive (ANLA) & Project Jukebox: Archival field tapes, transcripts, and oral histories from Circle (Danzhit Hanlįį), Fort Yukon (Gwichyaa), Venetie (Vįįhtąįį), Arctic Village (Vashrąįį K'ǫǫ), and Chalkyitsik (Jałk'iitsik).
• Universal Dependencies (UD_Gwichin-TueCL): Annotated Gwich'in syntactic treebank corpora.

4. Rules for Contributors & Downstream Apps

1. Do Not Commit Bulk Copyrighted or Restricted Archival Texts: Keep raw copyrighted dictionary PDFs and restricted Elder .wav audio files out of public Git commits (.gitignore excludes *.sqlite, *.db, *.pdf, *.wav, and audit_pages/). Commit only schema definitions, open-source engine code, and small, properly attributed illustrative paradigms.
2. Preserve Dialect & Community Coordinates: Never flatten Western Alaskan Gwich'in (AK_Western, Circle_99733) and Eastern/Canadian Gwich'in (CA_Eastern) into an unlabeled generic pool.
3. No Commercial Extraction of Language Data: Downstream Rosetta Stone-style apps or AI tutors built on this engine may not claim exclusive copyright over Gwich'in words, sentences, or Elder voice recordings.
4. Elder & Family Corrections Take Precedence: If a fluent Gwich'in Elder, speaker, or family representative flags an entry, spelling, or dialect note for correction or removal, that update supersedes any automated or dictionary-derived record immediately.