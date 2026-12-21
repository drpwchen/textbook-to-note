"""test_reading_order_check.py — the reading-order measurement and the end-of-run batch triage
(openspec change batch-triage-reading-order).

PDFs are built with fitz; the converted text is either written by hand (ordered / interleaved)
or produced by convert_pdf() itself.

  python converter/test_reading_order_check.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import convert as cv  # noqa: E402
import reading_order_check as roc  # noqa: E402
import triage_report  # noqa: E402

results = []
W, H = 595.0, 794.0


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def fill(width, tag, fontsize=9):
    words, out = (tag + " reading order column text line").split(), ""
    i = 0
    while True:
        nxt = (out + " " + words[i % len(words)]).strip()
        if fitz.get_text_length(nxt, fontname="helv", fontsize=fontsize) > width:
            return out
        out, i = nxt, i + 1


def lines_for(side, n, colw):
    return [fill(colw - 8, f"{side}{i:02d}") for i in range(n)]


def two_col_pdf(path, lx=141.7, rx=357.5, colw=205.8, n=20):
    doc = fitz.open()
    page = doc.new_page(width=W, height=H)
    page.insert_text((37, 40), "RESEARCH", fontname="helv", fontsize=9)
    page.insert_text((37, 775), "the bmj | footer", fontname="helv", fontsize=9)
    L, R = lines_for("L", n, colw), lines_for("R", n, colw)
    for x, col in ((lx, L), (rx, R)):
        for i, t in enumerate(col):
            page.insert_text((x, 120 + i * 12), t, fontname="helv", fontsize=9)
    doc.save(str(path))
    return L, R


def single_col_pdf(path):
    doc = fitz.open()
    page = doc.new_page(width=W, height=H)
    S = [fill(0.70 * W, f"S{i:02d}") for i in range(30)]
    for i, t in enumerate(S):
        page.insert_text((80, 100 + i * 12), t, fontname="helv", fontsize=9)
    doc.save(str(path))
    return S


tmp = Path(tempfile.mkdtemp(prefix="t2n_roc_"))
pdf = tmp / "bmj.pdf"
L, R = two_col_pdf(pdf)
ordered = tmp / "ordered.md"
ordered.write_text("<!-- page 1 -->\n\nRESEARCH\n" + "\n".join(L + R) + "\n", encoding="utf-8")
inter = tmp / "inter.md"
inter.write_text("<!-- page 1 -->\n\nRESEARCH\n" + "\n".join(x for p in zip(L, R) for x in p) + "\n",
                 encoding="utf-8")

# Scenario: one column after the other
r = roc.check_book(pdf, ordered)
check("ordered: verdict ok", r["verdict"] == "ok", r)
check("ordered: 1 page measured", r["pages_measured"] == 1, r)

# Scenario: interleaved columns (the 0.8.3 BMJ output)
r = roc.check_book(pdf, inter)
check("interleaved: verdict interleaved", r["verdict"] == "interleaved", r)
check("interleaved: page 1 listed with rate > 0.30",
      r["interleaved_pages"] and r["interleaved_pages"][0][0] == 1
      and r["interleaved_pages"][0][1] > roc.MAX_SWITCH_RATE, r)

# Scenario: partial interleave (two lines of a column at a time, rate ~0.5 — the BMJ pages measured 0.36-0.94)
pairs = tmp / "pairs.md"
pairs.write_text("<!-- page 1 -->\n" + "\n".join(x for i in range(0, 20, 2) for x in L[i:i + 2] + R[i:i + 2]),
                 encoding="utf-8")
r = roc.check_book(pdf, pairs)
check("pairs: rate ~0.5 is interleaved", r["verdict"] == "interleaved"
      and 0.4 < r["interleaved_pages"][0][1] < 0.6, r)

# Scenario: three columns narrower than a two-column line (openspec column-sort-three-columns)
pdf3 = tmp / "three.pdf"
doc3 = fitz.open()
page3 = doc3.new_page(width=603, height=783)
C3 = [lines_for(s, 20, 160) for s in "LMR"]
for x, col in zip((54, 223, 398), C3):
    for i, t in enumerate(col):
        page3.insert_text((x, 120 + i * 12), t, fontname="helv", fontsize=9)
doc3.save(str(pdf3))
md3 = tmp / "three.md"
md3.write_text("<!-- page 1 -->\n" + "\n".join(x for row in zip(*C3) for x in row), encoding="utf-8")
r = roc.check_book(pdf3, md3)
check("three columns interleaved: page 1 listed", [p for p, _ in r["interleaved_pages"]] == [1], r)
md3.write_text("<!-- page 1 -->\n" + "\n".join(sum(C3, [])), encoding="utf-8")
r = roc.check_book(pdf3, md3)
check("three columns in order: measured and ok",
      r["pages_measured"] == 1 and r["verdict"] == "ok", r)

# Scenario: single-column page is not measured
spdf = tmp / "single.pdf"
S = single_col_pdf(spdf)
smd = tmp / "single.md"
smd.write_text("<!-- page 1 -->\n" + "\n".join(S), encoding="utf-8")
r = roc.check_book(spdf, smd)
check("single column: unmeasured", r["verdict"] == "unmeasured" and r["pages_measured"] == 0, r)

# Failure scenario: the converted text does not contain the page's lines (OCR'd, edited)
other = tmp / "other.md"
other.write_text("<!-- page 1 -->\nsomething else entirely\n", encoding="utf-8")
r = roc.check_book(pdf, other)
check("lines not found: unmeasured, not interleaved", r["verdict"] == "unmeasured", r)

# Failure scenario: no page marker for the page
nomark = tmp / "nomark.md"
nomark.write_text("\n".join(x for p in zip(L, R) for x in p), encoding="utf-8")
r = roc.check_book(pdf, nomark)
check("no page marker: unmeasured", r["verdict"] == "unmeasured", r)

# Scenario: end to end through convert_pdf — the unchecked centre sort interleaves, 0.9.0 does not
def converted(env_check):
    saved = os.environ.get("T2N_COLUMN_GUTTER_CHECK")
    os.environ["T2N_COLUMN_GUTTER_CHECK"] = env_check
    try:
        out = tmp / f"conv{env_check}" / "full_text.md"
        out.parent.mkdir(exist_ok=True)
        cv.convert_pdf(str(pdf), str(out), "bmj")
        return out
    finally:
        os.environ.pop("T2N_COLUMN_GUTTER_CHECK", None)
        if saved is not None:
            os.environ["T2N_COLUMN_GUTTER_CHECK"] = saved

check("convert_pdf, check off: interleaved", roc.check_book(pdf, converted("0"))["verdict"] == "interleaved")
check("convert_pdf, check on: ok", roc.check_book(pdf, converted("1"))["verdict"] == "ok")

# Scenario: triage makes an interleaved book REVIEW (and names the pages)
corpus = tmp / "corpus"
for name, src in (("inter_book", inter), ("ordered_book", ordered)):
    (corpus / name).mkdir(parents=True)
    (corpus / name / "full_text.md").write_text(src.read_text(encoding="utf-8") * 3, encoding="utf-8")
tier, reasons = triage_report.triage({"book": "inter_book", "pdf": str(pdf), "pages": 1}, corpus)
check("triage: interleaved book is REVIEW", tier == "REVIEW", (tier, reasons))
check("triage: reason names page 1", any("interleaved" in x and "pages 1" in x for x in reasons), reasons)
tier, reasons = triage_report.triage({"book": "ordered_book", "pdf": str(pdf), "pages": 1}, corpus)
check("triage: ordered book has no reading-order reason",
      not any("interleaved" in x for x in reasons), reasons)
tier, reasons = triage_report.triage({"book": "inter_book", "pages": 1}, corpus)
check("triage: entry without pdf is not measured", not any("interleaved" in x for x in reasons), reasons)
tier, reasons = triage_report.triage({"book": "inter_book", "pdf": str(pdf), "pages": 1}, corpus,
                                     check_order=False)
check("triage: --no-reading-order skips it", not any("interleaved" in x for x in reasons), reasons)

# Scenario: --batch-dir end of run writes the manifest and the triage
saved_base = cv.OUTPUT_BASE
saved_env = os.environ.pop("T2N_BATCH_TRIAGE", None)
try:
    cv.OUTPUT_BASE = corpus
    e = cv._triage_entry("inter_book", pdf, {"pages": 1, "tables": 0, "warnings": ["w"]}, [1, 2])
    check("entry carries book, pdf, chapters, warnings",
          e["book"] == "inter_book" and e["pdf"] == str(pdf) and e["chapters"] == 2
          and e["warnings"] == ["w"], e)
    b = cv.write_batch_manifest([e])
    check("manifest written", json.loads((corpus / cv.BATCH_MANIFEST).read_text(encoding="utf-8"))[0]["book"]
          == "inter_book")
    check("triage written and returned", (corpus / cv.BATCH_TRIAGE).exists() and b
          and [x[0] for x in b["REVIEW"]] == ["inter_book"], b)
    (corpus / cv.BATCH_TRIAGE).unlink()
    os.environ["T2N_BATCH_TRIAGE"] = "0"
    b = cv.write_batch_manifest([e])
    check("T2N_BATCH_TRIAGE=0: no triage, manifest still appended",
          b is None and not (corpus / cv.BATCH_TRIAGE).exists()
          and len(json.loads((corpus / cv.BATCH_MANIFEST).read_text(encoding="utf-8"))) == 2)
    check("no entries: nothing written", cv.write_batch_manifest([]) is None)
finally:
    cv.OUTPUT_BASE = saved_base
    os.environ.pop("T2N_BATCH_TRIAGE", None)
    if saved_env is not None:
        os.environ["T2N_BATCH_TRIAGE"] = saved_env

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {detail}"))
print(f"\n{len(results) - len(fails)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
