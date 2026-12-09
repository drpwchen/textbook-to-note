"""Turn a batch manifest into a triage list: which books can be trusted, which need a human.

A large batch produces one manifest entry per book and a log too big to read. Every quality
signal needed to say "do not trust this book" -- flag rates, content-loss counts, an empty
markdown -- is already in the manifest, but nothing assembles them, so failures get found only
when a human happens to look. This script is that missing step: run it after a batch and it names
the books that need individual handling, with the reason and the evidence.

Tiers:
  BLOCKED   the markdown is unusable as a source (near-empty output, table pass never ran)
  REVIEW    usable but a specific claim in it can be wrong (data loss inside tables, high flag
            rate, dosage/threshold values flagged, two-column pages read interleaved) -- cite
            from it only after checking the PDF
  ODD       structurally strange but probably fine (chapter split way off, table count collapsed)
  OK        nothing tripped

Reading order (0.9.0): when an entry carries `pdf` and the book folder has a `full_text.md`,
`reading_order_check.check_book()` measures its two-column pages against the PDF; at least
`READING_ORDER_PAGES` interleaved pages make the book REVIEW. `--batch-dir` writes the manifest
and runs this triage itself at the end of a run (`T2N_BATCH_TRIAGE=0` turns that off).

Usage:
  python triage_report.py MANIFEST.json [--corpus DIR] [--json OUT.json] [--no-reading-order]
"""

import sys
if sys.version_info < (3, 10):  # before anything that needs 3.10 is evaluated
    sys.stderr.write("textbook-to-note needs Python 3.10 or newer (this is %d.%d.%d)\n"
                     % sys.version_info[:3])
    sys.exit(2)
import importlib.util as _ilu  # core packages present? (named, not imported or installed)
_missing = [_p for _m, _p in (("pymupdf", "pymupdf"), ("pdfplumber", "pdfplumber"),
                              ("PIL", "Pillow"), ("numpy", "numpy")) if _ilu.find_spec(_m) is None]
if _missing:
    sys.stderr.write("textbook-to-note: missing package(s): %s - run: pip install -r "
                     "requirements.txt (inside the tool's venv; AGENTS.md Step 2)\n"
                     % ", ".join(_missing))
    sys.exit(2)

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # repo root -> shared.config
sys.path.insert(0, str(Path(__file__).resolve().parent))  # reading_order_check
from shared.config import OUTPUT_DIR  # noqa: E402

# Thresholds are CALIBRATED AGAINST A REFERENCE CORPUS, not picked from intuition. Measured over
# the books of one production batch:
#     flag_rate          median 0.47  p90 0.67  max 0.92
#     content_loss_rate  median 0.10  p90 0.26  max 0.46
#     dosage tables      median 0     p90 6     max 60
#     chapters/page      median 0.10  p90 0.47  max 1.00
# An "absolute" threshold like flag_rate>0.40 sounds strict but flags 84% of the corpus, which is
# the same as flagging nothing. These sit near p90, so a flagged book is genuinely an outlier
# among its peers. Re-derive them (rerun the distribution) whenever the table pipeline changes --
# a pipeline that gets better makes yesterday's p90 flag half the shelf again.
MIN_BYTES_PER_PAGE = 500        # below this the text layer almost certainly failed
CONTENT_LOSS_RATE = 0.25        # p90 = 0.26
FLAG_RATE = 0.70                # p90 = 0.67
DOSAGE_TABLES = 10              # p90 = 6; clinical dose values, so kept tighter than the others
CHAPTERS_PER_PAGE = 0.50        # p90 = 0.47
TABLE_COLLAPSE = 0.50           # kept <50% of the previous run's table count
READING_ORDER_PAGES = 1         # interleaved two-column pages (reading_order_check) that make REVIEW


def reading_order(stats: dict, corpus: Path) -> dict | None:
    """reading_order_check result for this entry, or None when it cannot be measured (no
    `pdf`, no `full_text.md`, or the PDF is gone). An entry may carry it precomputed."""
    if "reading_order" in stats:
        return stats["reading_order"]
    pdf, ft = stats.get("pdf"), corpus / stats["book"] / "full_text.md"
    if not pdf or not Path(pdf).exists() or not ft.exists():
        return None
    import reading_order_check
    try:
        return reading_order_check.check_book(pdf, ft)
    except Exception as e:  # a report must not die on one unreadable PDF
        return {"verdict": "error", "error": repr(e), "interleaved_pages": [], "pages_measured": 0}


def triage(stats: dict, corpus: Path, check_order: bool = True) -> tuple[str, list[str]]:
    book = stats["book"]
    pages = max(stats.get("pages") or 0, 1)
    reasons = []
    tier = "OK"

    folder = corpus / book
    md_bytes = sum(f.stat().st_size for f in folder.rglob("*.md")) if folder.exists() else 0
    if md_bytes / pages < MIN_BYTES_PER_PAGE:
        tier = "BLOCKED"
        reasons.append(f"only {md_bytes/pages:.0f} bytes/page (text-layer extraction failed, or should have routed to OCR)")
    for w in stats.get("warnings", []):
        if "never ran on ANY page" in w:
            tier = "BLOCKED"
            reasons.append("table pass never ran on any page (no tables in the whole book)")
        elif "Surya OCR" in w:
            reasons.append("routed through OCR: no tables, and the body text is recognition output")

    loss = stats.get("content_loss_tables", 0)
    tables = stats.get("tables", 0)
    if tables and loss / tables > CONTENT_LOSS_RATE:
        tier = "BLOCKED" if tier == "BLOCKED" else "REVIEW"
        reasons.append(f"{loss}/{tables} tables lost real data ({loss/tables:.0%})")
    if stats.get("flag_rate", 0) > FLAG_RATE:
        tier = "BLOCKED" if tier == "BLOCKED" else "REVIEW"
        reasons.append(f"{stats['flag_rate']:.0%} of tables have unverified structure")

    dosage = sum(1 for _, rs in stats.get("review_queue", [])
                 if any("dosage" in r for r in rs))
    if dosage >= DOSAGE_TABLES:
        tier = "BLOCKED" if tier == "BLOCKED" else "REVIEW"
        reasons.append(f"{dosage} tables carry dosage/threshold values that may have landed in the wrong row")

    if stats.get("chapters", 0) / pages > CHAPTERS_PER_PAGE:
        tier = tier if tier in ("BLOCKED", "REVIEW") else "ODD"
        reasons.append(f"split into {stats['chapters']} chapters / {pages} pages (chapter splitter may be catching sub-headings)")
    ro = reading_order(stats, corpus) if check_order else None
    if ro and len(ro.get("interleaved_pages", [])) >= READING_ORDER_PAGES:
        bad = ro["interleaved_pages"]
        tier = "BLOCKED" if tier == "BLOCKED" else "REVIEW"
        reasons.append(f"{len(bad)} of {ro['pages_measured']} two-column pages read interleaved "
                       f"(pages {', '.join(str(p) for p, _ in bad[:10])}{' ...' if len(bad) > 10 else ''})")
    before = (stats.get("before") or {}).get("tables") or 0
    if before >= 50 and tables < before * TABLE_COLLAPSE:
        tier = tier if tier in ("BLOCKED", "REVIEW") else "ODD"
        reasons.append(f"table count {before} -> {tables} (usually false-positive removal, but worth spot-checking)")
    return tier, reasons


def report(manifest: list, corpus: Path, json_out=None, check_order: bool = True) -> dict:
    """Triage `manifest` entries, print the buckets, optionally write them as JSON; returns them."""
    # A manifest APPENDS one entry per conversion, so a book re-run after a fix appears twice and
    # the stale entry would be triaged alongside the fixed one. Last entry wins.
    manifest = list({s["book"]: s for s in manifest}.values())
    buckets = {"BLOCKED": [], "REVIEW": [], "ODD": [], "OK": []}
    for stats in manifest:
        tier, reasons = triage(stats, corpus, check_order)
        buckets[tier].append((stats["book"], reasons))

    total = sum(len(v) for v in buckets.values())
    print(f"triaged {total} books: BLOCKED {len(buckets['BLOCKED'])} / REVIEW {len(buckets['REVIEW'])} "
          f"/ ODD {len(buckets['ODD'])} / OK {len(buckets['OK'])}\n")
    for tier, header in [("BLOCKED", "not usable as a source -- re-run or change route"),
                         ("REVIEW", "usable, but check the source PDF before citing"),
                         ("ODD", "structurally odd -- a spot-check is enough")]:
        if not buckets[tier]:
            continue
        print(f"## {tier} -- {header}")
        for book, reasons in sorted(buckets[tier]):
            print(f"  {book}")
            for r in reasons:
                print(f"      - {r}")
        print()
    if json_out:
        Path(json_out).write_text(json.dumps(
            {t: [{"book": b, "reasons": r} for b, r in v] for t, v in buckets.items()},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"JSON -> {json_out}")
    return buckets


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--corpus", default=str(OUTPUT_DIR))
    ap.add_argument("--json", help="also write the triage as JSON here")
    ap.add_argument("--no-reading-order", action="store_true",
                    help="skip the reading-order measurement (it opens every book's PDF)")
    args = ap.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    report(manifest, Path(args.corpus), args.json, check_order=not args.no_reading_order)
    return 0


if __name__ == "__main__":
    # A console that cannot encode a marker like \u2713 (cp950, cp1252, redirected output) gets
    # "?" instead of a crash; on a UTF-8 stdout nothing changes.
    for _stream in (sys.stdout, sys.stderr):
        if getattr(_stream, "errors", None) == "strict" and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="replace")
    raise SystemExit(main())
