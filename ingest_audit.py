import csv
import re
import sqlite3
import unicodedata
from pathlib import Path
import fitz  # PyMuPDF

# Gwich'in specific target characters (NFC)
GWICHIN_SPECIALS = set("ąęįǫųĄĘĮǪŲłŁʼ’")

# Suspicious OCR artifacts common in legacy Athabaskan scans
SUSPICIOUS_PATTERNS = [
    (r"\ufffd", "replacement_char", 10),
    (r"[\u0300-\u036f]{2,}", "stacked_combining_marks", 6),
    (r"(?<=[a-zA-Z])[0-9](?=[a-zA-Z])", "digit_inside_word", 5),
    (r"(?<=[aeiouAEIOU])[1lI\|/](?=[aeiouAEIOU])", "barred_l_substitution", 4),
    (r"['`´]", "ascii_or_acute_apostrophe", 2),
    (r"[,;](?=[a-zA-Z])", "dropped_ogonek_hook", 4),
]

def normalize_gwichin(text: str) -> str:
    """Normalize to NFC and unify apostrophe variants to U+02BC for search."""
    nfc = unicodedata.normalize("NFC", text.strip())
    folded = re.sub(r"['’`´]", "ʼ", nfc)
    return folded

def score_line_corruption(line: str) -> tuple[int, list[str]]:
    """Return a corruption risk score and list of triggered flags."""
    score = 0
    flags = []
    for pattern, label, weight in SUSPICIOUS_PATTERNS:
        if re.search(pattern, line):
            score += weight
            flags.append(label)

    # Check if line has uncomposed combining marks even after NFC
    if any(unicodedata.category(ch) == "Mn" for ch in line):
        score += 3
        flags.append("uncomposed_diacritic")

    return score, flags

def init_db(db_path: Path, schema_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    return conn

def ingest_pdf(
    pdf_path: Path,
    source_doc: str,
    dialect_tag: str,
    domain_tag: str,
    conn: sqlite3.Connection,
    page_img_dir: Path,
    audit_rows: list[dict],
):
    doc = fitz.open(pdf_path)
    out_dir = page_img_dir / source_doc
    out_dir.mkdir(parents=True, exist_ok=True)

    for page_idx in range(len(doc)):
        page_num = page_idx + 1
        page = doc[page_idx]

        # Save 150 DPI reference PNG for human audit
        img_file = out_dir / f"page_{page_num:04d}.png"
        if not img_file.exists():
            pix = page.get_pixmap(dpi=150)
            pix.save(img_file)

        raw_text = page.get_text("text")
        for line_num, raw_line in enumerate(raw_text.splitlines(), start=1):
            nfc_line = unicodedata.normalize("NFC", raw_line).strip()
            if len(nfc_line) < 3:
                continue

            score, flags = score_line_corruption(nfc_line)
            norm_line = normalize_gwichin(nfc_line)
            flag_str = ",".join(flags) if flags else ""

            # Insert raw line into entries as quarantined candidate for structural splitting
            cur = conn.execute(
                """
                INSERT INTO entries (
                    headword, normalized_headword, english_gloss,
                    dialect_tag, domain_tag, source_doc, page_num,
                    verification_status, audit_flags, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'quarantined', ?, ?)
                """,
                (
                    nfc_line,
                    norm_line,
                    "[PENDING_GLOSS_SPLIT]",
                    dialect_tag,
                    domain_tag,
                    source_doc,
                    page_num,
                    flag_str,
                    f"line:{line_num}",
                ),
            )

            if score > 0 or any(ch in GWICHIN_SPECIALS for ch in nfc_line):
                audit_rows.append(
                    {
                        "risk_score": score,
                        "entry_id": cur.lastrowid,
                        "source_doc": source_doc,
                        "page_num": page_num,
                        "line_num": line_num,
                        "flags": flag_str,
                        "extracted_text": nfc_line,
                        "page_image": str(img_file),
                    }
                )

    conn.commit()

if __name__ == "__main__":
    base = Path(".")
    conn = init_db(base / "gwichin_lexicon.sqlite", base / "schema.sql")
    audit_queue = []

    sources = [
        {
            "pdf": base / "Gwichin book.pdf",
            "source_doc": "Peter_1979_Junior_Dict",
            "dialect_tag": "AK_Western",
            "domain_tag": "everyday",
        },
        {
            "pdf": base / "gsci_gsci_2003_dictionary.pdf",  # Update to exact filename
            "source_doc": "GSCI_Topical_Dict",
            "dialect_tag": "CA_Eastern",
            "domain_tag": "legal_topical",
        },
    ]

    for src in sources:
        if src["pdf"].exists():
            print(f"[+] Ingesting {src['pdf'].name}...")
            ingest_pdf(
                pdf_path=src["pdf"],
                source_doc=src["source_doc"],
                dialect_tag=src["dialect_tag"],
                domain_tag=src["domain_tag"],
                conn=conn,
                page_img_dir=base / "audit_pages",
                audit_rows=audit_queue,
            )
        else:
            print(f"[!] Missing file: {src['pdf']}")

    # Sort audit queue highest risk first
    audit_queue.sort(key=lambda r: (-r["risk_score"], r["source_doc"], r["page_num"]))

    with open(base / "audit_queue.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "risk_score",
                "entry_id",
                "source_doc",
                "page_num",
                "line_num",
                "flags",
                "extracted_text",
                "page_image",
            ],
        )
        writer.writeheader()
        writer.writerows(audit_queue)

    print(f"[+] Done. Wrote {len(audit_queue)} flagged rows to audit_queue.csv")
