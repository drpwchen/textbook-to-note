"""test_symbol_fonts.py — signs of publisher symbol fonts reach the markdown, and a pattern-split
chapter keeps the page of its opening text (openspec change symbol-fonts-and-opening-pages).
Synthetic PDFs and text only.

  python converter/test_symbol_fonts.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import convert as cv  # noqa: E402
import resplit as rs  # noqa: E402
import split_manifest as sm  # noqa: E402

results = []
TMP = Path(tempfile.mkdtemp())


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def make_pdf(name, runs, base="ABCDEF+MathematicalPi-One", differences="2 /H11021", tounicode=None,
             table=False) -> Path:
    """One page. `runs`: str = Helvetica text, int = one code in the symbol font. The symbol font has
    no embedded program: what matters is its /Differences and /ToUnicode."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 700), "Ordinary words around the sign so that the page has a text layer.")
    font = doc.get_new_xref()
    tu = ""
    if tounicode:
        x = doc.get_new_xref()
        doc.update_object(x, "<<>>")
        doc.update_stream(x, tounicode, new=True)
        tu = f"/ToUnicode {x} 0 R"
    enc = f"/Encoding<</Type/Encoding/Differences[{differences}]>>" if differences else "/Encoding/WinAnsiEncoding"
    doc.update_object(font, f"<</Type/Font/Subtype/Type1/BaseFont/{base}/FirstChar 0/LastChar 255"
                            f"/Widths[{' '.join(['600'] * 256)}]"
                            f"{enc}{tu}>>")
    kind, res = doc.xref_get_key(page.xref, "Resources")
    owner, prefix = (int(res.split()[0]), "") if kind == "xref" else (page.xref, "Resources/")
    kind, fonts = doc.xref_get_key(owner, prefix + "Font")
    if kind == "xref":
        doc.xref_set_key(int(fonts.split()[0]), "Sy", f"{font} 0 R")
    else:
        doc.xref_set_key(owner, prefix + "Font/Sy", f"{font} 0 R")
    helv = re.search(r"/(\w+)\s+\d+ 0 R", doc.xref_object(int(fonts.split()[0])) if kind == "xref"
                     else fonts).group(1)
    ops, x = [], 60
    for r in runs:
        if isinstance(r, int):
            ops.append(f"BT /Sy 11 Tf {x} 640 Td <{r:02X}> Tj ET")
            x += 12
        else:
            ops.append(f"BT /{helv} 11 Tf {x} 640 Td ({r}) Tj ET")
            x += 7 * len(r) + 6
    if table:
        for i in range(4):
            ops.append(f"50 {660 - 30 * i} m 450 {660 - 30 * i} l S")
        for cx in (50, 250, 450):
            ops.append(f"{cx} 660 m {cx} 570 l S")
        for i, row in enumerate((("Value", None), ("Dose", "10 mg"), ("Rate", "20 mg"))):
            for j, t in enumerate(row):
                if t and i:
                    ops.append(f"BT /{helv} 11 Tf {60 + 200 * j} {640 - 30 * i} Td ({t}) Tj ET")
    cont = doc.get_new_xref()
    doc.update_object(cont, "<<>>")
    doc.update_stream(cont, "\n".join(ops).encode("latin-1"), new=True)
    old = page.get_contents()
    doc.xref_set_key(page.xref, "Contents", "[" + " ".join(f"{c} 0 R" for c in old + [cont]) + "]")
    path = TMP / name
    doc.save(str(path))
    doc.close()
    return path


def convert(pdf: Path, off=False):
    out = TMP / (pdf.stem + ("_off" if off else "") + ".md")
    buf = io.StringIO()
    if off:
        os.environ["T2N_SYMBOL_FONTS"] = "0"
    try:
        with contextlib.redirect_stdout(buf):
            cv.convert_pdf(str(pdf), str(out), "Book")
    finally:
        os.environ.pop("T2N_SYMBOL_FONTS", None)
    return out.read_text(encoding="utf-8").split("<!-- page 1 -->", 1)[1], buf.getvalue()


def cmap(pairs) -> bytes:
    body = "".join(f"<{a}> <{b}>\n" for a, b in pairs)
    return (f"begincmap\n1 begincodespacerange\n<00> <FF>\nendcodespacerange\n{len(pairs)} beginbfchar\n"
            f"{body}endbfchar\nendcmap\n").encode()


# ── each sign on its own: name → character, code 2, no Unicode table ──
SIGNS = {"H11021": "<", "H11022": ">", "H11349": "≤", "H11350": "≥", "H11006": "±", "H11002": "−",
         "H11001": "+", "H11003": "×", "H11005": "="}
for gname, ch in SIGNS.items():
    md, _ = convert(make_pdf(f"{gname}.pdf", ["PaCO2", 2, "25 mmHg"], differences=f"2 /{gname}"))
    check(f"sign {ch} ({gname}) stands before the number",
          re.search(rf"PaCO2\s*{re.escape(ch)}\s*25 mmHg", md), md[-90:])
for gname, ch in {"C20": "≤", "C21": "≥", "C6": "±", "C0": "−", "C2": "×"}.items():
    md, _ = convert(make_pdf(f"adv_{gname}.pdf", ["PaCO2", 2, "25 mmHg"], base="ABCDEF+XyzAdvP4C4E74",
                             differences=f"2 /{gname}"))
    check(f"sign {ch} ({gname}, Adv font) stands before the number",
          re.search(rf"PaCO2\s*{re.escape(ch)}\s*25 mmHg", md), md[-90:])

all_names = list(SIGNS)
pdf = make_pdf("all.pdf", list(range(2, 2 + len(all_names))), differences="2 " + " ".join("/" + n for n in all_names))
md, _ = convert(pdf)
check("all signs in order", "".join(SIGNS.values()) in re.sub(r"\s", "", md), md[-90:])
# codes 9, 10 and 13 are white space to an extractor: a sign on them vanished as well
md, _ = convert(make_pdf("ws.pdf", ["x", 9, "5"], differences="9 /H11021"))
check("a sign on a white-space code", re.search(r"x\s*<\s*5", md), md[-60:])

# ── off switch, source untouched ──
pdf = make_pdf("lt.pdf", ["PaCO2", 2, "25 mmHg"])
before = (hashlib.sha256(pdf.read_bytes()).hexdigest(), pdf.stat().st_mtime_ns)
md_off, _ = convert(pdf, off=True)
md_on, said = convert(pdf)
check("T2N_SYMBOL_FONTS=0 gives the old text (sign missing)", "<" not in md_off and "25 mmHg" in md_off)
check("on and off differ only by the sign",
      re.sub(r"[\s<]", "", md_on) == re.sub(r"\s", "", md_off), (md_on, md_off))
check("source PDF not written", before == (hashlib.sha256(pdf.read_bytes()).hexdigest(), pdf.stat().st_mtime_ns))
check("no note when every name is known", "[note]" not in said, said)

# ── a standard name drawn as another shape ──
quarter = cmap([("BC", "00BC"), ("FE", "00FE")])
md, _ = convert(make_pdf("adv.pdf", ["n", 0xBC, "12", 0xFE, "3"], base="ABCDEF+AdvP4C4E74",
                         differences="188 /onequarter 254 /thorn", tounicode=quarter))
check("Adv font: onequarter is =, thorn is +", re.search(r"n\s*=\s*12\s*\+\s*3", md) and "¼" not in md, md[-60:])
md, _ = convert(make_pdf("advwin.pdf", ["n", 0xBC, "67"], base="ABCDEF+AdvP4C4E74", differences=None))
check("Adv font without glyph names (WinAnsi): code 188 is =", re.search(r"n\s*=\s*67", md) and "¼" not in md, md[-60:])
md, _ = convert(make_pdf("smt.pdf", ["change", 31, "2.1"], base="ABCDEF+SymbolMT", differences="31 /g16"))
check("SymbolMT g16 is −", re.search(r"change\s*−\s*2\.1", md), md[-60:])
md, _ = convert(make_pdf("g16.pdf", ["change", 31, "2.1"], base="ABCDEF+Other", differences="31 /g16"))
check("g16 in another font is not −", "−" not in md, md[-60:])
md, _ = convert(make_pdf("helv.pdf", ["about", 0xBC, "of"], base="Helvetica", differences="188 /onequarter"))
check("another font: onequarter stays ¼", "¼" in md, md[-60:])
pdf = make_pdf("bracket.pdf", ["x", 2, "5"], base="ABCDEF+AdvP4C4E46", differences="2 /C20")
check("C20 in an unlisted font is not ≤", "≤" not in convert(pdf)[0])

# ── the PDF's own usable value wins; other entries of its table survive ──
md, _ = convert(make_pdf("own.pdf", ["a", 2, "b", 3, "c"], differences="2 /H9262 /H11021",
                         tounicode=cmap([("02", "00B5")])))
check("own ToUnicode value kept, missing one added", re.search(r"a\s*µ\s*b\s*<\s*c", md), md[-60:])

# ── a name nobody has checked ──
pdf = make_pdf("unknown.pdf", ["x", 2, "5"], differences="2 /H99999")
md, said = convert(pdf)
check("unknown name: text as with the switch off", md == convert(pdf, off=True)[0])
check("unknown name: one line names it", len([l for l in said.splitlines() if "H99999" in l]) == 1, said)

# ── table cell ──
pdf = make_pdf("table.pdf", ["Limit", 2, "25"], table=True)
import pdfplumber  # noqa: E402
import symbol_fonts as sf  # noqa: E402
doc = fitz.open(str(pdf))
fonts = sf.repair_symbol_fonts(doc)["fonts"]
with pdfplumber.open(str(pdf)) as pl:
    raw = "".join(c["text"] for c in pl.pages[0].chars)
with pdfplumber.open(str(pdf)) as pl:
    n = sf.repair_plumber_fonts(pl, fonts)
    cells = json.dumps(pl.pages[0].extract_tables(), ensure_ascii=False)
check("table cell: < instead of (cid:2)", "(cid:2)" in raw and n == 1 and "<" in cells and "(cid:" not in cells, cells)
md, _ = convert(pdf)
check("converted table has no (cid:", "(cid:" not in md and "<" in md, md[-200:])


# ── pattern split: the opening text keeps its page ──
def split(text):
    d = Path(tempfile.mkdtemp())
    cv.split_into_chapters(text, d, 12, pdf_path=None)
    return {f.name: f.read_text(encoding="utf-8") for f in sorted(d.glob("ch*.md"))}


def book(p9):
    return ("Source: `book.pdf`\n\n<!-- page 4 -->\n\nChapter 1\n\nfirst body\n\n<!-- page 9 -->\n\n" + p9 +
            "\n\n<!-- page 10 -->\n\nmore of chapter two\n\n<!-- page 11 -->\n\nChapter 3\n\nshort chapter\n")


mid = split(book("tail of chapter one\n\nChapter 2\n\nopening text"))
one, two, three = (mid[k] for k in ("ch01_Chapter_1.md", "ch02_Chapter_2.md", "ch03_Chapter_3.md"))
check("mid-page heading: file starts with its page", two.startswith("<!-- page 9 -->\nChapter 2"), two[:60])
check("mid-page heading: previous file keeps page 9 and its text",
      one.rstrip().endswith("tail of chapter one") and "<!-- page 9 -->" in one, one)
check("a chapter shorter than a page has its page", three.lstrip().startswith("<!-- page 11 -->"), three)
top = split(book("Chapter 2\n\nopening text"))
check("heading at the top of the page: marker moves",
      top["ch02_Chapter_2.md"].startswith("<!-- page 9 -->") and "page 9" not in top["ch01_Chapter_1.md"], top)
src = book("tail of chapter one\n\nChapter 2\n\nopening text")
joined = "\n".join(mid[k] for k in sorted(mid))
plain = lambda t: [l for l in t.split("\n") if l.strip() and "<!-- page" not in l]
check("no line lost, added or reordered", plain(joined) == plain(src))
nomark = split("Chapter 1\n\nabc\n\nChapter 2\n\ndef\n")
check("no markers in the book: none added", not any("<!-- page" in t for t in nomark.values()), nomark)

# ── manifest of a resplit book, pattern split and carried files ──
def resplit(files: dict):
    root = Path(tempfile.mkdtemp())
    (root / "in" / "Book").mkdir(parents=True)
    (root / "pdf").mkdir()
    for n, t in files.items():
        (root / "in" / "Book" / n).write_text(t, encoding="utf-8")
    cfg = {"Book": {"method": "pattern"}} if "full_text.md" in files else {}
    rs.resplit_book(root / "in" / "Book", root / "out", rs.PdfIndex([root / "pdf"]), cfg, {}, True)
    b = root / "out" / "Book"
    return b, json.loads((b / "_manifest.json").read_text(encoding="utf-8"))


for label, page9 in (("mid-page", "tail of chapter one\n\nChapter 2\n\nopening text"),
                     ("top of page", "Chapter 2\n\nopening text")):
    b, man = resplit({"full_text.md": book(page9)})
    start = {f["file"]: f["pdf_page_start"] for f in man["files"]}
    check(f"resplit, {label}: chapter 2 starts on page 9", start.get("ch02_Chapter_2.md") == 9, start)
    check(f"resplit, {label}: valid", sm.validate_book(b)["ok"], sm.validate_book(b)["errors"])
    old = {"ch01_first_body.md": "<!-- page 4 -->\n\nfirst body\n\n<!-- page 9 -->\n\n" + page9.split("Chapter 2")[0],
           "ch02_opening_text.md": "Chapter 2\n\nopening text\n\n<!-- page 10 -->\n\nmore\n\n<!-- page 11 -->\n\ntail",
           "ch03_short_chapter.md": "Chapter 3\n\nshort chapter\n"}
    b, man = resplit(old)
    start = {f["file"]: (f["pdf_page_start"], f["pdf_page_end"]) for f in man["files"]}
    check(f"carried, {label}: pages", start == {"ch01_first_body.md": (4, 9 if label == "mid-page" else 4),
                                                "ch02_opening_text.md": (9, 11), "ch03_short_chapter.md": (11, 11)}, start)
    check(f"carried, {label}: valid", sm.validate_book(b)["ok"], sm.validate_book(b)["errors"])
    check(f"carried, {label}: only markers changed", plain("\n".join(old.values())) == plain(
        "\n".join((b / n).read_text(encoding="utf-8") for n in sorted(old))))
b, man = resplit({"ch01_A.md": "Source: `a.pdf`\n\n<!-- page 1 -->\n\na\n\n<!-- page 2 -->\n\nb",
                  "ch02_B.md": "Source: `b.pdf`\n\n<!-- page 1 -->\n\nc"})
check("carried file with its own Source gets no marker",
      (b / "ch02_B.md").read_text(encoding="utf-8").startswith("Source:"))
b, man = resplit({"ch01_A.md": "no pages here", "ch02_B.md": "nor here"})
check("carried book without markers: none added",
      not any("<!-- page" in p.read_text(encoding="utf-8") for p in b.glob("ch*.md")))

# --- old split files whose page cannot be known -------------------------------------------------
import resplit as _rs  # noqa: E402
_long = "text without any page marker. " * 700  # 21,000 characters: more than one page holds
_t = [("ch01_a.md", "<!-- page 1 -->\nA\n\n<!-- page 9 -->\nend of a"),
      ("ch02_b.md", "# B\n" + _long), ("ch03_c.md", "# C\nopening of c\n\n<!-- page 10 -->\nmore")]
check("carried: a marker-less file longer than a page gets no page", not _rs.carried_page_starts(_t))
_t[1] = ("ch02_b.md", "# B\nshort chapter")
_n = _rs.carried_page_starts(_t)
check("carried: a short marker-less file between page 9 and page 10 is on page 9",
      _n.get("ch02_b.md", "").startswith("<!-- page 9 -->") and _n.get("ch03_c.md", "").startswith("<!-- page 9 -->"))
_n = _rs.carried_page_starts([_t[0], ("ch02_b.md", "# B\n" + _long + "\n\n<!-- page 10 -->\nmore")])
check("carried: a long opening (a big table) right before page 10 is on page 9", _n.get("ch02_b.md", "").startswith("<!-- page 9 -->"))
_n = _rs.carried_page_starts([_t[0], ("ch02_b.md", "# B\nshort"), ("ch03_c.md", "# C\n" + _long)])
check("carried: marker-less files at the end that do not fit on the last page get none", not _n, str(_n)[:80])

failed = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"\n       {str(detail)[:400]}"))
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
