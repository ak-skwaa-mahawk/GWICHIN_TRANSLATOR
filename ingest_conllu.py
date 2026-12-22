import argparse
import json
import sqlite3
import unicodedata
from pathlib import Path


def nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value).strip()


def parse_conllu(path: Path) -> list[dict]:
    sentences: list[dict] = []
    meta: dict[str, str] = {}
    tokens: list[dict] = []

    def flush() -> None:
        if not tokens:
            return
        parts: list[str] = []
        for tok in tokens:
            parts.append(tok["form"])
            if "SpaceAfter=No" not in tok["misc"].split("|"):
                parts.append(" ")
        text = meta.get("text") or "".join(parts).strip()
        translation = (
            meta.get("text_en")
            or meta.get("gloss")
            or meta.get("translation")
        )
        sentences.append(
            {
                "sent_id": meta.get("sent_id", ""),
                "gwichin_text": nfc(text),
                "english_translation": nfc(translation) if translation else None,
                "tokens": tokens,
            }
        )

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            flush()
            meta = {}
            tokens = []
            continue
        if line.startswith("#"):
            if "=" in line:
                key, val = line[1:].split("=", 1)
                meta[key.strip()] = val.strip()
            continue

        cols = raw_line.split("\t")
        if len(cols) < 10:
            continue
        token_id = cols[0]
        # Skip multiword tokens (e.g. 1-2) and empty nodes (e.g. 1.1)
        if "-" in token_id or "." in token_id:
            continue

        tokens.append(
            {
                "id": token_id,
                "form": nfc(cols[1]),
                "lemma": nfc(cols[2]),
                "upos": cols[3],
                "head": cols[6],
                "deprel": cols[7],
                "misc": cols[9],
            }
        )

    flush()
    return sentences


def load_treebank(
    db_path: Path,
    conllu_path: Path,
    source_doc: str = "TueCL_v2.15",
    status: str = "audited",
) -> int:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    # Ensure idempotent re-imports if sent_id is already recorded
    existing = {
        row[0]
        for row in conn.execute(
            "SELECT conllu_metadata FROM examples WHERE source_doc = ?",
            (source_doc,),
        )
        if row[0]
    }
    seen_ids = set()
    for blob in existing:
        try:
            seen_ids.add(json.loads(blob).get("sent_id"))
        except json.JSONDecodeError:
            pass

    inserted = 0
    for sent in parse_conllu(conllu_path):
        if sent["sent_id"] and sent["sent_id"] in seen_ids:
            continue
        metadata = json.dumps(
            {
                "sent_id": sent["sent_id"],
                "tokens": sent["tokens"],
            },
            ensure_ascii=False,
        )
        conn.execute(
            """
            INSERT INTO examples (
                entry_id, gwichin_text, english_translation,
                conllu_metadata, source_doc, page_num,
                verification_status, audit_flags
            ) VALUES (NULL, ?, ?, ?, ?, 0, ?, NULL)
            """,
            (
                sent["gwichin_text"],
                sent["english_translation"],
                metadata,
                source_doc,
                status,
            ),
        )
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest UD_Gwichin-TueCL CoNLL-U into SQLite.")
    parser.add_argument("conllu", type=Path, help="Path to .conllu file")
    parser.add_argument("--db", type=Path, default=Path("gwichin_lexicon.sqlite"))
    parser.add_argument("--source-doc", default="TueCL_v2.15")
    parser.add_argument(
        "--status",
        default="audited",
        choices=["quarantined", "audited", "rejected"],
    )
    args = parser.parse_args()

    count = load_treebank(args.db, args.conllu, args.source_doc, args.status)
    print(f"[+] Inserted {count} sentences from {args.conllu.name} into {args.db}")


if __name__ == "__main__":
    main()
