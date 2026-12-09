"""test_split_at_heading.py — a bookmark split cuts at the chapter's heading line, not at the
top of its page (openspec change split-at-heading). Synthetic text and PDFs only.

A chapter that begins mid-page used to take the previous chapter's last lines of that page with
it; a search index chunking file by file then saw one sentence as two fragments.

  python converter/test_split_at_heading.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import contextlib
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


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


MARK = re.compile(r"^<!-- page \d+ -->$")
TAIL = "of the mandible and arcing upward to cross the mandible."


def text_of(pages: dict, n_pages: int, preface="Source: `book.pdf`") -> str:
    parts = [preface] if preface else []
    for p in range(1, n_pages + 1):
        parts.append(f"<!-- page {p} -->")
        parts.append(pages.get(p, f"Body text of page {p}."))
    return "\n\n".join(parts) + "\n"


# chapter 2 ("Facial Muscles") starts mid-page 19: the last line of chapter 1 is above it
PAGES = {
    18: "three branches beginning up to 2 cm below the ramus",
    19: TAIL + "\n\nFACIAL MUSCLES\n\nThe muscles of facial expression are.",
    10: "FACIAL NERVE\n\nIntro of the nerve.",
    30: "CONCLUSION\n\nThe end.",
}
FT = text_of(PAGES, 34)
TOC = [[1, "Facial Nerve", 10], [1, "Facial Muscles", 19], [1, "Conclusion", 30]]


def split(content, toc, env=None):
    d = Path(tempfile.mkdtemp())
    old = os.environ.pop("T2N_SPLIT_AT_HEADING", None)
    try:
        if env is not None:
            os.environ["T2N_SPLIT_AT_HEADING"] = env
        cv.split_by_bookmarks(content, d, toc)
    finally:
        os.environ.pop("T2N_SPLIT_AT_HEADING", None)
        if old is not None:
            os.environ["T2N_SPLIT_AT_HEADING"] = old
    return {f.name: f.read_text(encoding="utf-8") for f in sorted(d.glob("ch*.md"))}


def lines_of(files):
    return [l for n in sorted(files) for l in files[n].split("\n")]


# ── S1: the previous chapter's last sentence stays in the previous file ──
A_NAME, B_NAME, C_NAME = "ch01_Facial_Nerve.md", "ch02_Facial_Muscles.md", "ch03_Conclusion.md"
new = split(FT, TOC)
old = split(FT, TOC, env="0")
a, b, c = new[A_NAME], new[B_NAME], new[C_NAME]
check("S1 file names unchanged", sorted(new) == sorted(old), (sorted(new), sorted(old)))
check("S1 previous file ends with the carried-over sentence tail",
      TAIL in a and a.index("<!-- page 19 -->") < a.index(TAIL), a[-120:])
check("S1 heading is not in the previous file", "FACIAL MUSCLES" not in a, a[-120:])
check("S1 new file is the marker copy then the heading line",
      b.split("\n")[:2] == ["<!-- page 19 -->", "FACIAL MUSCLES"], b.split("\n")[:3])
check("S1 the tail sentence is in exactly one file", sum(TAIL in v for v in new.values()) == 1)
check("S1 page-top split put the tail in the NEW file (the bug this fixes)",
      TAIL in old[B_NAME] and TAIL not in old[A_NAME])
check("S1 files not touching the cut are byte-identical to the page-top split",
      c == old[C_NAME] and new["ch00_Front_Matter.md"] == old["ch00_Front_Matter.md"])

# no line removed or reordered: drop the one copied marker, join → the page-top split's text
joined_new = []
for name in sorted(new):
    ls = new[name].split("\n")
    if name == B_NAME:
        ls = ls[1:]  # the copied marker
    joined_new += ls
check("S1 joining the files (copied marker removed) equals the page-top split's text",
      joined_new == lines_of(old))

# ── S2: heading already first on its page → bytes identical, no marker copied ──
ft2 = text_of({10: "FACIAL NERVE\n\nx", 19: "FACIAL MUSCLES\n\nbody", 30: "CONCLUSION\n\ny"}, 34)
check("S2 heading first on its page: identical to the page-top split",
      split(ft2, TOC) == split(ft2, TOC, env="0"))

# ── S3: title not on its page → page-top split, no error ──
ft3 = text_of({18: "tail of chapter one", 19: "more tail\n\nSomething else entirely\n\nbody"}, 34)
check("S3 title not found: identical to the page-top split",
      split(ft3, TOC) == split(ft3, TOC, env="0"))
# a line that merely contains the title is not the heading (exact equality only)
ft3b = text_of({18: "tail", 19: "more tail\n\nSee FACIAL MUSCLES in chapter 4.\n\nbody"}, 34)
check("S3 a line containing the title is not a match",
      split(ft3b, TOC) == split(ft3b, TOC, env="0"))
# a title with fewer than 4 alphanumerics is never searched
ft3c = text_of({18: "tail", 19: "more tail\n\nIX\n\nbody"}, 34)
check("S3 title under 4 characters: page-top split",
      split(ft3c, [[1, "One", 10], [1, "IX", 19], [1, "Three", 30]]) ==
      split(ft3c, [[1, "One", 10], [1, "IX", 19], [1, "Three", 30]], env="0"))

# ── S4: two bookmarks on one page keep the page-top split ──
toc4 = [[1, "Facial Nerve", 10], [1, "Part I", 19], [2, "Facial Muscles", 19], [1, "Conclusion", 30]]
check("S4 same-page run: identical to the page-top split",
      split(FT, toc4) == split(FT, toc4, env="0"))
# out-of-order neighbour: identical
toc4b = [[1, "Facial Nerve", 25], [1, "Facial Muscles", 19], [1, "Conclusion", 30]]
check("S4 out-of-order bookmarks: identical to the page-top split",
      split(FT, toc4b) == split(FT, toc4b, env="0"))

# a same-page run whose headings are all on the page: the run starts at its first heading,
# the files written stay the same (only the last member of the run gets a file)
ft4r = text_of({18: "three branches", 19: TAIL + "\n\nMICROSCOPIC ANATOMY\n\nanatomy text\n\nFACIAL MUSCLES\n\nmuscle text"}, 34)
toc4r = [[1, "Facial Nerve", 10], [2, "Microscopic Anatomy", 19], [2, "Facial Muscles", 19],
         [1, "Conclusion", 30]]
n4r, o4r = split(ft4r, toc4r), split(ft4r, toc4r, env="0")
check("S4 run: same file names as the page-top split", sorted(n4r) == sorted(o4r), (sorted(n4r), sorted(o4r)))
muscles_f = [k for k in n4r if "Facial_Muscles" in k][0]
check("S4 run: the tail stays in the previous file, the run's file opens at its first heading",
      TAIL in n4r["ch01_Facial_Nerve.md"] and
      n4r[muscles_f].split("\n")[:2] == ["<!-- page 19 -->", "MICROSCOPIC ANATOMY"] and
      "FACIAL MUSCLES" in n4r[muscles_f], n4r[muscles_f][:80])
check("S4 run: nothing else changed",
      n4r["ch04_Conclusion.md"] == o4r["ch04_Conclusion.md"])
# one heading of the run missing from the page → the whole run keeps the page-top split
ft4m = text_of({18: "three branches", 19: TAIL + "\n\nFACIAL MUSCLES\n\nmuscle text"}, 34)
check("S4 run with a heading not on the page: identical to the page-top split",
      split(ft4m, toc4r) == split(ft4m, toc4r, env="0"))
# the same-page merge switched off: runs are left alone (they would turn into marker-only files)
os.environ["T2N_SPLIT_SAME_PAGE_MERGE"] = "0"
try:
    n4z, o4z = split(ft4r, toc4r), split(ft4r, toc4r, env="0")
finally:
    os.environ.pop("T2N_SPLIT_SAME_PAGE_MERGE")
check("S4 run with T2N_SPLIT_SAME_PAGE_MERGE=0: identical to the page-top split", n4z == o4z)

# a cut must never bring a file into existence: the Cover is marker-only today (not written);
# the subtitle line above the title would have made it a file
ft4c = text_of({1: "", 2: "", 3: "A Clinical Approach to\n\nGERIATRIC REHABILITATION\n\nFOURTH EDITION", 10: "CONTENTS\n\nx"}, 34)
toc4c = [[1, "Cover", 1], [1, "Geriatric Rehabilitation", 3], [1, "Contents", 10]]
check("S4 a marker-only previous file is not given text: identical to the page-top split",
      split(ft4c, toc4c) == split(ft4c, toc4c, env="0") and "ch01_Cover.md" not in split(ft4c, toc4c),
      sorted(split(ft4c, toc4c)))

# ── S5: kill switch ──
check("S5 T2N_SPLIT_AT_HEADING=0 restores the page-top split",
      old[B_NAME].startswith("<!-- page 19 -->\n\n" + TAIL))

# ── S6: a chapter label above the title moves with it; a wrapped title is found ──
ft6 = text_of({18: "tail of one", 19: "end of the sentence.\n\nCHAPTER 2\n\nFACIAL MUSCLES\n\nbody"}, 34)
n6 = split(ft6, TOC)
b6 = n6[B_NAME]
check("S6 'CHAPTER 2' label moves with the title",
      b6.split("\n")[:3] == ["<!-- page 19 -->", "CHAPTER 2", ""] and "end of the sentence." not in b6,
      b6.split("\n")[:4])
check("S6 previous file keeps the sentence end", "end of the sentence." in n6[A_NAME], sorted(n6))
# a bare number moves with the title only when it is the bookmark's chapter number
ft6n = text_of({18: "tail of one", 19: "end of the sentence.\n\n2\n\nFACIAL MUSCLES\n\nbody"}, 34)
toc6n = [[1, "Facial Nerve", 10], [1, "2 Facial Muscles", 19], [1, "Conclusion", 30]]
b6n = split(ft6n, toc6n)["ch02_2_Facial_Muscles.md"]
check("S6 a bare '2' equal to the bookmark's chapter number moves with the title",
      b6n.split("\n")[:3] == ["<!-- page 19 -->", "2", ""], b6n.split("\n")[:4])
ft6p = text_of({18: "tail of one", 19: "end of the sentence.\n\n590\n\nFACIAL MUSCLES\n\nbody"}, 34)
n6p = split(ft6p, TOC)
check("S6 a printed page number above the title stays in the previous file",
      "590" in n6p[A_NAME] and n6p[B_NAME].split("\n")[:2] == ["<!-- page 19 -->", "FACIAL MUSCLES"],
      n6p[B_NAME].split("\n")[:3])
# a letter-spaced label ("C H A P T E R  2") moves with the title too
ft6s = text_of({18: "tail of one", 19: "end of the sentence.\n\nC H A P T E R  2\n\nFACIAL MUSCLES\n\nbody"}, 34)
b6s = split(ft6s, TOC)[B_NAME]
check("S6 a letter-spaced 'C H A P T E R  2' label moves with the title",
      b6s.split("\n")[:2] == ["<!-- page 19 -->", "C H A P T E R  2"], b6s.split("\n")[:3])
# only a printed page number above the title: nothing worth moving, page-top split
ft6q = text_of({18: "tail", 19: "523\n\nFACIAL MUSCLES\n\nbody"}, 34)
check("S6 only a bare page number above the title: identical to the page-top split",
      split(ft6q, TOC) == split(ft6q, TOC, env="0"))
# a title printed twice on its page (a running header, a generic word): the FIRST line is the
# cut — never after the real heading, so no text of the chapter itself is moved out
ft6a = text_of({18: "tail", 19: "more tail\n\nFACIAL MUSCLES\n\nbody\n\nFACIAL MUSCLES\n\nbody two"}, 34)
n6a = split(ft6a, TOC)
check("S6 a title printed twice on its page: cut at the first, the second stays in the chapter",
      "more tail" in n6a[A_NAME] and n6a[B_NAME].count("FACIAL MUSCLES") == 2 and
      n6a[B_NAME].split("\n")[:2] == ["<!-- page 19 -->", "FACIAL MUSCLES"], n6a[B_NAME][:90])
ft6b = text_of({18: "tail", 19: "rest of it.\n\nMANAGEMENT OF THE FACIAL\nPARALYSIS PATIENT\n\nbody"}, 34)
toc6b = [[1, "Facial Nerve", 10], [1, "Management of the Facial Paralysis Patient", 19],
         [1, "Conclusion", 30]]
n6b = split(ft6b, toc6b)
b6b = n6b[[k for k in n6b if k.startswith("ch02")][0]]
check("S6 a title wrapped over two lines is found",
      b6b.split("\n")[:2] == ["<!-- page 19 -->", "MANAGEMENT OF THE FACIAL"], b6b.split("\n")[:3])
# the printed heading is broken mid-word by the extractor and the same words open the body text
# below it: the cut is at the heading (spaces are not compared), not at the body line
ft6c = text_of({18: "tail", 19: "rest of it.\n\nRE HABILITATION OF THE FACIAL\nPARALYSIS PATIENT\n\n"
                "Rehabilitation of the facial paralysis patient\nrequires a team.\n\nbody"}, 34)
toc6c = [[1, "Facial Nerve", 10], [1, "Rehabilitation of the Facial Paralysis Patient", 19],
         [1, "Conclusion", 30]]
n6c = split(ft6c, toc6c)
b6c = n6c[[k for k in n6c if k.startswith("ch02")][0]]
a6c = n6c[[k for k in n6c if k.startswith("ch01")][0]]
check("S6 a heading broken mid-word is found, not the later body line with the same words",
      b6c.split("\n")[:2] == ["<!-- page 19 -->", "RE HABILITATION OF THE FACIAL"] and
      "RE HABILITATION" not in a6c and "rest of it." in a6c, (b6c.split("\n")[:3], a6c[-80:]))

# ── S7: end to end through resplit: manifest pages, validator, reconstruct ──
tmp = Path(tempfile.mkdtemp())
corpus, pdfs, out = tmp / "corpus", tmp / "pdfs", tmp / "out"
(corpus / "Book").mkdir(parents=True)
pdfs.mkdir()
(corpus / "Book" / "full_text.md").write_text(FT, encoding="utf-8")
doc = fitz.open()
for p in range(34):
    doc.new_page().insert_text((72, 72), f"page {p + 1}")
doc.set_toc(TOC)
doc.save(str(pdfs / "Book.pdf"))
doc.close()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = rs.run(corpus, out, [str(pdfs)])
man = json.loads((out / "Book" / "_manifest.json").read_text(encoding="utf-8"))
nerve = [f for f in man["files"] if f["title"] == "Facial Nerve"][0]
muscles = [f for f in man["files"] if f["title"] == "Facial Muscles"][0]
check("S7 resplit exit 0", code == 0, buf.getvalue()[-200:])
check("S7 'Facial Nerve' ends on page 19, 'Facial Muscles' starts on page 19",
      (nerve["pdf_page_end"], muscles["pdf_page_start"]) == (19, 19),
      (nerve["pdf_page_end"], muscles["pdf_page_start"]))
v = sm.validate_book(out / "Book")
check("S7 the book validates (no page_overlap)", v["ok"], v["errors"])
sec = {s["title"]: s["file"] for s in man["sections"]}
check("S7 the section on the shared page maps to the file that carries its title",
      sec.get("Facial Muscles") == muscles["file"], sec)
files = [p for p in (out / "Book").iterdir() if p.name.startswith("ch")]
rebuilt = rs.reconstruct_full_text(out / "Book", files)
check("S7 reconstruct_full_text reproduces full_text.md (the copied marker is dropped)",
      rebuilt.strip() == FT.strip() or
      re.sub(r"\n+", "\n", rebuilt).strip() == re.sub(r"\n+", "\n", FT).strip(),
      rebuilt[:200])
env_old = os.environ.get("T2N_SPLIT_AT_HEADING")
os.environ["T2N_SPLIT_AT_HEADING"] = "0"
try:
    out0 = tmp / "out0"
    with contextlib.redirect_stdout(io.StringIO()):
        rs.run(corpus, out0, [str(pdfs)])
finally:
    if env_old is None:
        os.environ.pop("T2N_SPLIT_AT_HEADING")
    else:
        os.environ["T2N_SPLIT_AT_HEADING"] = env_old
man0 = json.loads((out0 / "Book" / "_manifest.json").read_text(encoding="utf-8"))
m0 = {f["title"]: f for f in man0["files"]}
check("S7 kill switch: pages touch nothing (nerve ends 18, muscles starts 19)",
      (m0["Facial Nerve"]["pdf_page_end"], m0["Facial Muscles"]["pdf_page_start"]) == (18, 19))
check("S7 kill-switch book validates", sm.validate_book(out0 / "Book")["ok"])

# ── S8: the validator still fails a real overlap ──
a_ok = "<!-- page 18 -->\nx\n<!-- page 19 -->\ntail text"
b_ok = "<!-- page 19 -->\nHEADING\nbody\n<!-- page 20 -->\nmore"
check("S8 shares_cut_page: mid-page cut", sm.shares_cut_page(a_ok, b_ok, 19))
check("S8 A ends with the bare marker → not a cut",
      not sm.shares_cut_page("<!-- page 18 -->\nx\n<!-- page 19 -->\n", b_ok, 19))
check("S8 B does not open with the marker → not a cut",
      not sm.shares_cut_page(a_ok, "intro\n<!-- page 19 -->\nHEADING", 19))
check("S8 A's last marker is another page → not a cut",
      not sm.shares_cut_page("<!-- page 18 -->\nx\n<!-- page 20 -->\ny", b_ok, 19))
bad = tmp / "bad"
import shutil  # noqa: E402
shutil.copytree(out / "Book", bad / "Book")
nf = bad / "Book" / muscles["file"]
nf.write_text(nf.read_text(encoding="utf-8").replace("<!-- page 19 -->", "<!-- page 18 -->", 1),
              encoding="utf-8")
mf = json.loads((bad / "Book" / "_manifest.json").read_text(encoding="utf-8"))
for f in mf["files"]:
    if f["file"] == muscles["file"]:
        f["pdf_page_start"] = 18
(bad / "Book" / "_manifest.json").write_text(json.dumps(mf), encoding="utf-8")
vb = sm.validate_book(bad / "Book")
check("S8 a file starting a page early still fails page_overlap",
      "page_overlap" in {e["check"] for e in vb["errors"]}, vb["errors"])

# ── S9: deep headings find their page's heading in whichever file holds it ──
env_prev = os.environ.get("T2N_SPLIT_DEEP_HEADINGS")
os.environ["T2N_SPLIT_DEEP_HEADINGS"] = "1"
try:
    toc9 = TOC + [[3, "The muscles of facial expression are.", 19]]
    n9 = split(FT, toc9)
finally:
    if env_prev is None:
        os.environ.pop("T2N_SPLIT_DEEP_HEADINGS")
    else:
        os.environ["T2N_SPLIT_DEEP_HEADINGS"] = env_prev
check("S9 deep heading inserted in the file that holds the line (copied marker tried second)",
      any("## The muscles of facial expression are." in t for t in n9.values()), sorted(n9))

# ── report ──
fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or not detail else f"  — {detail}"))
print(f"\n{len(results) - len(fails)}/{len(results)} pass")
sys.exit(1 if fails else 0)
