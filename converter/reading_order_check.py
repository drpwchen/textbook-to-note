"""reading_order_check.py — do a converted book's multi-column pages read one column at a time? Read-only.

Every other check in this repo looks at characters, pages and chapters. A page whose columns
come out interleaved line by line (left, right, left, right) has every character right and every
page marker right, so it passes all of them — the BMJ defect fixed in 0.9.0 was found by a person
reading the output. This measures reading order directly, from the PDF's own geometry:

  1. On each page of the source PDF, find the columns of a three-column layout
     (`convert.find_three_columns`) or else the one text gutter
     (`convert.find_text_gutter`) — the measurements the converter's own checks use. A page with
     neither is not multi-column and is not measured.
  2. Take the column-width lines of each column and find each one in that page's section of
     the converted `full_text.md` (`<!-- page N -->` to the next marker). A line is used only if
     its first `KEY_CHARS` characters, after the converter's own `clean_text()`, occur exactly
     once in the section.
  3. switch rate = adjacent located lines (in output order) that sit in different columns /
     (located lines − 1). One column after the other gives a few switches per page (one per
     band); interleaved columns give about one per line.

A page is `interleaved` when at least `MIN_LINES` column lines were located and the switch rate
exceeds `MAX_SWITCH_RATE`. Row-laid tables (whose content stream is row by row, and right) also
switch sides on every row, so a page is a reason to look, not proof of a defect: this is a
report, never a gate.

  python converter/reading_order_check.py PDF FULL_TEXT_MD [--json FILE]
"""
from __future__ import annotations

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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MIN_LINES = 10          # located column lines a page needs before its rate means anything
MAX_SWITCH_RATE = 0.30  # BMJ defect pages measured 0.75; reading-ordered pages 0.00-0.10
KEY_CHARS = 24          # prefix of a line used to find it in the output

_PAGE = re.compile(r"<!-- page (\d+) -->")
_WS = re.compile(r"\s+")


def _norm(s: str) -> str:
    return _WS.sub(" ", s).strip()


def page_sections(md_text: str) -> dict[int, str]:
    """{page number: normalised text between its marker and the next}. A page marker that occurs
    twice (a chapter file's copied marker) keeps the longer section."""
    out: dict[int, str] = {}
    marks = list(_PAGE.finditer(md_text))
    for m, nxt in zip(marks, marks[1:] + [None]):
        body = md_text[m.end(): nxt.start() if nxt else len(md_text)]
        n = int(m.group(1))
        t = _norm(body)
        if len(t) > len(out.get(n, "")):
            out[n] = t
    return out


def page_order(page, section: str, cv) -> dict | None:
    """Switch rate of one PDF page's column lines as they appear in `section`, or None when the
    page has no gutters or too few locatable column lines."""
    d = page.get_text("dict")
    upright = []
    for blk in d.get("blocks", []):
        if blk.get("type") != 0:
            continue
        for ln in blk.get("lines", []):
            dx, dy = ln.get("dir", (1.0, 0.0))
            if abs(dx - 1.0) > 1e-3 or abs(dy) > 1e-3:
                continue
            txt = "".join(s.get("text", "") for s in ln.get("spans", []))
            if txt.strip():
                bb = ln["bbox"]
                upright.append((bb[0], bb[1], bb[2], bb[3], txt))
    w, x0 = page.rect.width, page.rect.x0
    three = cv.find_three_columns(upright, w, x0)
    if three is not None:
        sides = zip("LMR", three)
    else:
        gx = cv.find_text_gutter(upright, w, x0)
        if gx is None:
            return None
        cols = cv._column_lines(upright, w)
        sides = (("L", [c for c in cols if c[2] <= gx]), ("R", [c for c in cols if c[0] >= gx]))
    located = []
    for side, c in ((s, c) for s, lines in sides for c in lines):
        key = _norm(cv.clean_text(c[4]))[:KEY_CHARS]
        if len(key) < KEY_CHARS or key.endswith("-"):
            continue
        pos = section.find(key)
        if pos < 0 or section.find(key, pos + 1) >= 0:
            continue
        located.append((pos, side))
    if len(located) < MIN_LINES:
        return None
    located.sort()
    sw = sum(1 for a, b in zip(located, located[1:]) if a[1] != b[1])
    return {"lines": len(located), "switches": sw, "rate": round(sw / (len(located) - 1), 3)}


def check_book(pdf_path: str | Path, full_text: str | Path) -> dict:
    """Per-book summary: pages measured, interleaved pages [(page, rate)], and the verdict
    `interleaved` (at least one page over the line) / `ok` / `unmeasured` (no multi-column page)."""
    import pymupdf as fitz
    import convert as cv
    sections = page_sections(Path(full_text).read_text(encoding="utf-8", errors="replace"))
    measured, bad = 0, []
    with fitz.open(str(pdf_path)) as doc:
        for i, page in enumerate(doc):
            sec = sections.get(i + 1)
            if not sec:
                continue
            r = page_order(page, sec, cv)
            if r is None:
                continue
            measured += 1
            if r["rate"] > MAX_SWITCH_RATE:
                bad.append([i + 1, r["rate"]])
    verdict = "unmeasured" if not measured else ("interleaved" if bad else "ok")
    return {"pages_measured": measured, "interleaved_pages": bad, "verdict": verdict}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pdf")
    ap.add_argument("full_text")
    ap.add_argument("--json", metavar="FILE")
    a = ap.parse_args(argv)
    r = check_book(a.pdf, a.full_text)
    print(f"{r['verdict']}: {len(r['interleaved_pages'])} of {r['pages_measured']} measured pages "
          f"interleaved" + (f" (pages {', '.join(str(p) for p, _ in r['interleaved_pages'][:20])})"
                            if r["interleaved_pages"] else ""))
    if a.json:
        Path(a.json).write_text(json.dumps(r, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    # A console that cannot encode a marker like \u2713 (cp950, cp1252, redirected output) gets
    # "?" instead of a crash; on a UTF-8 stdout nothing changes.
    for _stream in (sys.stdout, sys.stderr):
        if getattr(_stream, "errors", None) == "strict" and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="replace")
    sys.exit(main())
