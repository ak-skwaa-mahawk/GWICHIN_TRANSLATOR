import argparse
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

from slot_engine import VhitzeeGwichinEngine, ingest_vectors, seed_circle_examples


def normalize_nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text.strip())


def normalize_search_key(text: str) -> str:
    nfc = normalize_nfc(text)
    return re.sub(r"['’`´]", "ʼ", nfc)


def escape_fts5_query(raw_query: str) -> str:
    """Wrap whitespace-separated tokens in double quotes to prevent FTS5 syntax errors on glottals/hyphens."""
    tokens = [t.strip() for t in raw_query.strip().split() if t.strip()]
    if not tokens:
        return '""'
    escaped = [f'"{tok.replace(chr(34), chr(34) * 2)}"' for tok in tokens]
    return " AND ".join(escaped)


def connect_db(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}. Run schema.sql first.")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def has_table(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def cmd_stats(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    print("=== Lexicon Entries ===")
    rows = conn.execute(
        """
        SELECT source_doc, dialect_tag, verification_status, COUNT(*) AS cnt
        FROM entries
        GROUP BY source_doc, dialect_tag, verification_status
        ORDER BY source_doc, verification_status
        """
    ).fetchall()
    if not rows:
        print("  (no entries yet)")
    for r in rows:
        print(f"  {r['source_doc']} [{r['dialect_tag']}] | {r['verification_status']}: {r['cnt']}")

    print("\n=== Attested Examples ===")
    ex_rows = conn.execute(
        """
        SELECT source_doc, verification_status, COUNT(*) AS cnt
        FROM examples
        GROUP BY source_doc, verification_status
        """
    ).fetchall()
    if not ex_rows:
        print("  (no examples yet)")
    for r in ex_rows:
        print(f"  {r['source_doc']} | {r['verification_status']}: {r['cnt']}")

    print("\n=== 11-Slot Verb Vectors ===")
    if not has_table(conn, "verb_slot_vectors"):
        print("  (verb_slot_vectors table not initialized; run schema_slots.sql)")
    else:
        vec_rows = conn.execute(
            """
            SELECT dialect_tag, community_tag, audit_status, COUNT(*) AS cnt
            FROM verb_slot_vectors
            GROUP BY dialect_tag, community_tag, audit_status
            ORDER BY community_tag, audit_status
            """
        ).fetchall()
        if not vec_rows:
            print("  (no verb slot vectors yet; run `workbench.py seed-vectors`)")
        for r in vec_rows:
            print(f"  {r['community_tag']} [{r['dialect_tag']}] | {r['audit_status']}: {r['cnt']}")

    conn.close()


def cmd_audit_next(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    query = """
        SELECT id, headword, english_gloss, dialect_tag, source_doc, page_num, audit_flags, notes
        FROM entries
        WHERE verification_status = 'quarantined'
    """
    params: list = []
    if args.source_doc:
        query += " AND source_doc = ?"
        params.append(args.source_doc)

    # Prioritize rows with non-empty audit_flags first, then page order
    query += " ORDER BY (CASE WHEN audit_flags IS NOT NULL AND audit_flags != '' THEN 0 ELSE 1 END), source_doc, page_num, id LIMIT ?"
    params.append(args.limit)

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("[+] No quarantined entries matching filter.")
        conn.close()
        return

    for r in rows:
        img_hint = f"audit_pages/{r['source_doc']}/page_{r['page_num']:04d}.png"
        print("-" * 72)
        print(f"ID: {r['id']} | Source: {r['source_doc']} (p. {r['page_num']}) | Dialect: {r['dialect_tag']}")
        print(f"Flags: {r['audit_flags'] or 'none'} | Notes: {r['notes'] or ''}")
        print(f"Image: {img_hint}")
        print(f"Raw Headword : {r['headword']}")
        print(f"Current Gloss: {r['english_gloss']}")
    print("-" * 72)
    conn.close()


def cmd_promote(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    row = conn.execute("SELECT * FROM entries WHERE id = ?", (args.id,)).fetchone()
    if not row:
        print(f"[!] Entry ID {args.id} not found.")
        conn.close()
        return

    new_headword = normalize_nfc(args.headword) if args.headword else row["headword"]
    new_norm = normalize_search_key(new_headword)
    new_gloss = normalize_nfc(args.gloss) if args.gloss else row["english_gloss"]
    new_pos = args.pos if args.pos is not None else row["pos"]
    new_notes = args.notes if args.notes is not None else row["notes"]

    if new_gloss == "[PENDING_GLOSS_SPLIT]":
        print("[!] Refusing to promote row while gloss is still [PENDING_GLOSS_SPLIT]. Pass --gloss.")
        conn.close()
        return

    conn.execute(
        """
        UPDATE entries
        SET headword = ?,
            normalized_headword = ?,
            english_gloss = ?,
            pos = ?,
            notes = ?,
            verification_status = 'audited',
            audit_flags = NULL
        WHERE id = ?
        """,
        (new_headword, new_norm, new_gloss, new_pos, new_notes, args.id),
    )
    conn.commit()
    print(f"[+] Promoted ID {args.id} -> '{new_headword}' ({new_gloss}) [audited]")
    conn.close()


def cmd_reject(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    cur = conn.execute(
        """
        UPDATE entries
        SET verification_status = 'rejected',
            notes = COALESCE(notes || ' | ', '') || ?
        WHERE id = ?
        """,
        (f"rejected: {args.reason}", args.id),
    )
    conn.commit()
    if cur.rowcount:
        print(f"[+] Marked ID {args.id} as rejected ({args.reason}).")
    else:
        print(f"[!] Entry ID {args.id} not found.")
    conn.close()


def cmd_search(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    norm_q = normalize_search_key(args.query)
    fts_q = escape_fts5_query(norm_q)

    status_filter = "" if args.include_quarantined else "AND e.verification_status = 'audited'"
    dialect_filter = "AND e.dialect_tag = ?" if args.dialect else ""

    sql = f"""
        SELECT e.id, e.headword, e.english_gloss, e.pos, e.dialect_tag,
               e.domain_tag, e.source_doc, e.page_num, e.verification_status
        FROM entries_fts f
        JOIN entries e ON e.id = f.rowid
        WHERE entries_fts MATCH ?
        {status_filter}
        {dialect_filter}
        ORDER BY (CASE e.verification_status WHEN 'audited' THEN 0 ELSE 1 END), rank
        LIMIT ?
    """
    params: list = [fts_q]
    if args.dialect:
        params.append(args.dialect)
    params.append(args.limit)

    hits = conn.execute(sql, params).fetchall()
    print(f"=== Lexicon Matches for '{args.query}' (FTS: {fts_q}) ===")
    if not hits:
        print("  Unattested in filtered lexicon (try --include-quarantined or verify with a fluent speaker).")
    for h in hits:
        badge = "AUDITED" if h["verification_status"] == "audited" else "QUARANTINED"
        pos_str = f" ({h['pos']})" if h["pos"] else ""
        print(
            f"  [{badge}] #{h['id']} {h['headword']}{pos_str} -> {h['english_gloss']} "
            f"[{h['dialect_tag']} | {h['source_doc']} p.{h['page_num']}]"
        )

    # Also search attested syntactic examples (e.g. TueCL_v2.15) via substring match
    like_pattern = f"%{normalize_nfc(args.query)}%"
    ex_hits = conn.execute(
        """
        SELECT id, gwichin_text, english_translation, conllu_metadata, source_doc, page_num
        FROM examples
        WHERE verification_status = 'audited'
          AND (gwichin_text LIKE ? OR english_translation LIKE ?)
        LIMIT ?
        """,
        (like_pattern, like_pattern, args.limit),
    ).fetchall()

    print(f"\n=== Attested Examples Matching '{args.query}' ===")
    if not ex_hits:
        print("  No matching sentences in examples table.")
    for ex in ex_hits:
        trans = f" -> {ex['english_translation']}" if ex["english_translation"] else ""
        print(f"  [{ex['source_doc']} #{ex['id']}] {ex['gwichin_text']}{trans}")
        if args.show_syntax and ex["conllu_metadata"]:
            try:
                meta = json.loads(ex["conllu_metadata"])
                tok_summary = " ".join(f"{t['form']}/{t['upos']}" for t in meta.get("tokens", []))
                print(f"      UPOS: {tok_summary}")
            except json.JSONDecodeError:
                pass

    # Also search 11-slot morphological vectors if initialized
    if has_table(conn, "verb_slot_vectors"):
        vec_status = "" if args.include_quarantined else "AND audit_status = 'audited'"
        vec_hits = conn.execute(
            f"""
            SELECT vector_id, surface_gwichin, english_gloss, math_formula,
                   dialect_tag, community_tag, audit_status
            FROM verb_slot_vectors
            WHERE (surface_gwichin LIKE ? OR english_gloss LIKE ? OR s11_stem LIKE ?)
              {vec_status}
            LIMIT ?
            """,
            (like_pattern, like_pattern, like_pattern, args.limit),
        ).fetchall()

        print(f"\n=== 11-Slot Verb Vectors Matching '{args.query}' ===")
        if not vec_hits:
            print("  No matching 11-slot verb vectors.")
        for vh in vec_hits:
            badge = "AUDITED" if vh["audit_status"] == "audited" else "QUARANTINED"
            print(
                f"  [{badge}] V#{vh['vector_id']} {vh['surface_gwichin']} -> {vh['english_gloss']} "
                f"[{vh['community_tag']}]"
            )
            print(f"      Formula: {vh['math_formula']}")

    conn.close()


def cmd_seed_vectors(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    if not has_table(conn, "verb_slot_vectors"):
        schema_slots = Path("schema_slots.sql")
        if not schema_slots.exists():
            conn.close()
            raise FileNotFoundError("verb_slot_vectors table missing and schema_slots.sql not found.")
        conn.executescript(schema_slots.read_text(encoding="utf-8"))

    seeds = seed_circle_examples()
    seed_ids = ingest_vectors(conn, seeds)
    print(f"[+] Seeded {len(seed_ids)} audited Circle/AK_Western base vectors: {seed_ids}")

    if args.with_inversions:
        derived = [
            VhitzeeGwichinEngine.invert_vector(
                seeds[1], parent_id=seed_ids[1], new_gloss="I love you"
            ),
            VhitzeeGwichinEngine.invert_vector(
                seeds[2],
                parent_id=seed_ids[2],
                new_gloss="I handed [a solid compact object] to you",
            ),
        ]
        derived_ids = ingest_vectors(conn, derived)
        print(f"[+] Generated {len(derived_ids)} quarantined T(V) inversions for review: {derived_ids}")

    conn.close()


def cmd_audit_vectors(args: argparse.Namespace) -> None:
    conn = connect_db(args.db)
    if not has_table(conn, "verb_slot_vectors"):
        print("[!] verb_slot_vectors table not found. Run `workbench.py seed-vectors` or apply schema_slots.sql.")
        conn.close()
        return

    query = """
        SELECT v.vector_id, v.parent_vector_id, v.surface_gwichin, v.english_gloss,
               v.math_formula, v.collisions_json, v.dialect_tag, v.community_tag,
               v.source_citation, p.surface_gwichin AS parent_surface
        FROM verb_slot_vectors v
        LEFT JOIN verb_slot_vectors p ON v.parent_vector_id = p.vector_id
        WHERE v.audit_status = 'quarantined'
    """
    params: list = []
    if args.community:
        query += " AND v.community_tag = ?"
        params.append(args.community)

    query += " ORDER BY v.vector_id ASC LIMIT ?"
    params.append(args.limit)

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("[+] No quarantined verb slot vectors awaiting review.")
        conn.close()
        return

    for r in rows:
        print("-" * 72)
        print(f"Vector #{r['vector_id']} | {r['dialect_tag']} ({r['community_tag']})")
        if r["parent_vector_id"]:
            print(f"Parent    : #{r['parent_vector_id']} ({r['parent_surface']})")
        print(f"Source    : {r['source_citation']}")
        print(f"Gwich'in  : {r['surface_gwichin']}")
        print(f"Gloss     : {r['english_gloss']}")
        print(f"Formula   : {r['math_formula']}")
        collisions = json.loads(r["collisions_json"])
        if collisions:
            print(f"Collisions: {' | '.join(collisions)}")

        choice = input("[a]udit/approve, [g]loss-edit & approve, [d]elete, [s]kip, [q]uit > ").strip().lower()
        if choice == "a":
            with conn:
                conn.execute(
                    "UPDATE verb_slot_vectors SET audit_status = 'audited' WHERE vector_id = ?",
                    (r["vector_id"],),
                )
            print(f"[+] Vector #{r['vector_id']} promoted to 'audited'.")
        elif choice == "g":
            updated_gloss = normalize_nfc(input("New English gloss > "))
            if updated_gloss:
                with conn:
                    conn.execute(
                        """
                        UPDATE verb_slot_vectors
                        SET english_gloss = ?, audit_status = 'audited'
                        WHERE vector_id = ?
                        """,
                        (updated_gloss, r["vector_id"]),
                    )
                print(f"[+] Vector #{r['vector_id']} updated and promoted to 'audited'.")
        elif choice == "d":
            with conn:
                conn.execute("DELETE FROM verb_slot_vectors WHERE vector_id = ?", (r["vector_id"],))
            print(f"[+] Vector #{r['vector_id']} deleted.")
        elif choice == "q":
            break

    print("-" * 72)
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gwich'in Provenance-First Lexicon & Audit CLI")
    parser.add_argument("--db", type=Path, default=Path("gwichin_lexicon.sqlite"))
    sub = parser.add_subparsers(dest="command", required=True)

    p_stats = sub.add_parser("stats", help="Show counts by source, dialect, and verification status")
    p_stats.set_defaults(func=cmd_stats)

    p_audit = sub.add_parser("audit-next", help="Inspect next quarantined entries for manual review")
    p_audit.add_argument("--source-doc", help="Filter by source_doc (e.g. Peter_1979_Junior_Dict)")
    p_audit.add_argument("--limit", type=int, default=5)
    p_audit.set_defaults(func=cmd_audit_next)

    p_promote = sub.add_parser("promote", help="Clean headword/gloss and promote entry to audited")
    p_promote.add_argument("id", type=int, help="Entry ID")
    p_promote.add_argument("--headword", help="Corrected Gwich'in headword (NFC)")
    p_promote.add_argument("--gloss", help="Corrected English gloss")
    p_promote.add_argument("--pos", help="Part of speech tag")
    p_promote.add_argument("--notes", help="Optional dialect or usage note")
    p_promote.set_defaults(func=cmd_promote)

    p_reject = sub.add_parser("reject", help="Reject OCR noise or non-entry line")
    p_reject.add_argument("id", type=int, help="Entry ID")
    p_reject.add_argument("--reason", default="ocr_noise", help="Reason for rejection")
    p_reject.set_defaults(func=cmd_reject)

    p_search = sub.add_parser("search", help="Search FTS5 lexicon, attested examples, and 11-slot vectors")
    p_search.add_argument("query", help="Gwich'in or English search term")
    p_search.add_argument("--dialect", help="Filter by dialect_tag (e.g. AK_Western, CA_Eastern)")
    p_search.add_argument("--include-quarantined", action="store_true", help="Include unverified rows")
    p_search.add_argument("--show-syntax", action="store_true", help="Print UPOS token tags for TueCL matches")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.set_defaults(func=cmd_search)

    p_seed_vec = sub.add_parser("seed-vectors", help="Seed Circle/AK_Western 11-slot verb vectors")
    p_seed_vec.add_argument(
        "--with-inversions",
        action="store_true",
        help="Also generate quarantined T(V) directional inversions for review",
    )
    p_seed_vec.set_defaults(func=cmd_seed_vectors)

    p_audit_vec = sub.add_parser("audit-vectors", help="Review and promote quarantined 11-slot verb vectors")
    p_audit_vec.add_argument("--community", help="Filter by community_tag (e.g. Circle_99733)")
    p_audit_vec.add_argument("--limit", type=int, default=10)
    p_audit_vec.set_defaults(func=cmd_audit_vectors)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
