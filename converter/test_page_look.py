#!/usr/bin/env python3
"""The page look (openspec change page-look): patient_check.py, pc_check.py, and page_check.py `look`, `retype`,
`settle`. The model's part is played by this file: it writes the answers. No model, no network, no OCR engine
(a stand-in prints the adapter's lines). Every name, number and date below is invented. Exit 0 all pass, 1 any failure."""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SAMPLE = REPO / "examples" / "sample" / "OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def run(script, out, *args, **extra):
    env = {k: v for k, v in os.environ.items() if k not in ("SURYA_VENV_PY", "SURYA_ADAPTER", "T2N_PDF_ROOTS", "BOOKS_DIR")}
    env.update(OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8", **extra)
    p = subprocess.run([sys.executable, "-B", str(HERE / script), *map(str, args)], capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode("utf-8") + p.stderr.decode("utf-8", "replace")


def answer(folder, verdicts=None, fenced=False):
    """What the model does with one folder: `ok`, or for the pages in `verdicts` one error."""
    for f in folder.glob("page_*.txt"):
        n = int(f.stem[5:])
        a = {"errors": [{"text_says": "25 mm Hg", "page_shows": "< 25 mm Hg"}] if n in (verdicts or ()) else [],
             "verdict": "redo" if n in (verdicts or ()) else "ok"}
        text = json.dumps(a)
        (folder / f"answer_{n:04d}.json").write_text(f"```json\n{text}\n```" if fenced else text, encoding="utf-8")


def pages_of(md):
    parts = re.split(rb"(?m)^<!-- page (\d+) -->\r?\n", md.read_bytes())
    return dict(zip(map(int, parts[1::2]), parts[2::2]))


def make_book(root, name, edit=None):
    """The sample as a converted book with 12 pages; `edit(doc)` changes the PDF first."""
    out = root / f"o_{name}"
    with pymupdf.open(SAMPLE) as doc:
        doc.select(range(12))
        if edit:
            edit(doc)
        doc.save(root / f"{name}.pdf")
    code, log = run("convert.py", out, root / f"{name}.pdf")
    assert code == 0, log
    return out, out / name, out / "_page_check" / name


def test_look(root):
    out, book, work = make_book(root, "book")
    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "book")
    check("look: nothing is handed out before the user agreed; exit 3, cost for this book, estimate named as one",
          code == 3 and not work.exists() and "US$0.02" in log and "US$0.28" in log and "ESTIMATE" in log
          and "Pro" in log and "nothing found" in log, (code, log))
    code, log = pc("retype", "book", "--pages", "3")
    check("retype: not before the user agreed either", code == 3 and not work.exists(), (code, log))
    code, log = pc("look", "book", "--user-agreed", "--batches", "2")
    dirs = sorted(work.glob("look_*"))
    names = [sorted(f.name for f in d.iterdir()) for d in dirs]
    check("look: 2 folders of 5 pages, image and text for each, a PROMPT.md, exit 1",
          code == 1 and names == [["PROMPT.md"] + sorted(f"page_{p:04d}.{e}" for p in r for e in ("jpg", "txt"))
                                  for r in (range(1, 6), range(6, 11))], (code, log, names))
    pix = pymupdf.Pixmap(str(dirs[0] / "page_0003.jpg"))
    patches = -(-pix.width // 28) * -(-pix.height // 28)
    check("the image is as large as the model takes it: 4,784 patches at most, more than 1,100 px",
          4500 < patches <= 4784 and max(pix.width, pix.height) > 2000, (pix.width, pix.height, patches))
    text = (dirs[0] / "page_0003.txt").read_text(encoding="utf-8")
    check("every text file carries the whole instruction with the table line, and no comment of the converter",
          "A table written as loose lines" in text and 'verdict = "redo"' in text and "<!--" not in text
          and "answer_NNNN.json" in (dirs[0] / "PROMPT.md").read_text(encoding="utf-8"), text[-300:])
    code, log = pc("look", "book", "--batches", "2")
    check("asked again before anybody answered: the same two folders, no question a second time",
          code == 1 and sorted(work.glob("look_*")) == dirs and "cost" not in log, (code, log))

    answer(dirs[0], fenced=True)
    answer(dirs[1], {7, 8})
    (dirs[1] / "answer_0009.json").write_text("I could not", encoding="utf-8")
    code, log = pc("look", "book")
    left = sorted(f.stem for f in work.glob("look_*/page_*.txt"))
    check("an answer that cannot be read is named and that page stays; the last pages are handed out",
          code == 1 and "answer_0009.json" in log and left == ["page_0009", "page_0011", "page_0012"] and not dirs[0].exists(), (left, log))
    check("wrong pages are named with what was seen", "to redo: 7-8" in log and "< 25 mm Hg" in log, log)
    for d in work.glob("look_*"):
        answer(d)
    code, log = pc("look", "book")
    check("all looked at, wrong pages not redone: exit 1 and still unchecked",
          code == 1 and "to redo: 7-8" in log and pc("status", "book")[0] == 1, (code, log))
    code, log = pc("record", "book", "--looked", "1-12", "--bad", "none")
    check("record does not get past the pages `look` found wrong", code == 2 and "7-8" in log, (code, log))

    before = pages_of(book / "full_text.md")
    code, log = pc("retype", "book")
    d = work / "type_001"
    check("retype: the wrong pages as images in one folder, no old text next to them",
          code == 1 and sorted(f.name for f in d.iterdir()) == ["PROMPT.md", "page_0007.jpg", "page_0008.jpg"], (code, log))
    long = "New text of the page, typed from its image. " * 200
    (d / "new.md").write_text(f"<!-- page 7 -->\n{long}\n<!-- page 8 -->\nOnly the right column.\n", encoding="utf-8")
    code, log = pc("retype", "book", "--how", "Model X")
    after = pages_of(book / "full_text.md")
    check("retype: takes the new text, other pages byte-identical, folder gone, exit 0",
          code == 0 and b"typed from its image" in after[7] and b"read again: Model X" in after[7] and not d.exists()
          and all(after[p] == before[p] for p in before if p not in (7, 8)), (code, log))
    check("a page that came back much shorter is named", "page 8" in log and "shorter" in log and "page 7 yourself" not in log, log)
    code, log = pc("look", "book")
    again = sorted(f.stem for f in work.glob("look_*/page_*.txt"))
    check("redone pages are looked at once more, only those", code == 1 and again == ["page_0007", "page_0008"], (code, again, log))
    answer(next(work.glob("look_*")), {7})
    code, log = pc("look", "book")
    check("then the book is checked, exit 0; wrong twice or too short is in doubt, with the reason",
          code == 0 and log.count("checked, 2 pages in doubt") == 1 and "page 7: text" in log and "page 8: much shorter" in log
          and not work.exists(), (code, log))
    pc("settle", "book", "--pages", "7,8", "--as", "good")
    code, log = pc("status", "book")
    check("settle --as good: somebody compared them, no page in doubt", code == 0 and log.splitlines()[0] == "checked", log)
    pc("settle", "book", "--pages", "8", "--as", "doubt")
    check("settle --as doubt: listed again", "1 pages in doubt" in pc("status", "book")[1])
    md = book / "full_text.md"
    md.write_bytes(md.read_bytes().replace(b"New text of the page", b"Other text of the page", 1))
    check("an answer counts only for the text it was given for: changed text is unchecked", pc("status", "book")[0] == 1)


def test_blank_and_scan(root):
    def edit(doc):
        doc.new_page(pno=4)                                    # page 5: white paper
        rect = doc[8].rect                                     # page 9: a picture of a page, no text
        img = doc[8].get_pixmap(dpi=60).tobytes("jpeg")
        doc.delete_page(8)
        doc.new_page(pno=8, width=rect.width, height=rect.height).insert_image(rect, stream=img)
    out, book, work = make_book(root, "mixed", edit)
    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "mixed", "--user-agreed")
    check("a page whose text cannot be checked for patient data needs an answer of its own",
          code == 3 and "not checked, no text on them: 9" in log and "--no-patient-data" in log and not work.exists(), (code, log))
    code, log = pc("look", "mixed", "--user-agreed", "--no-patient-data")
    out_pages = {int(f.stem[5:]) for f in work.glob("look_*/page_*.txt")}
    check("white paper and pages without text are not sent to be compared: nothing to compare",
          code == 1 and out_pages == set(range(1, 14)) - {5, 9} and "to redo: 9" in log, (code, sorted(out_pages), log))
    src = root / "blank.md"
    src.write_text("An introduction that nobody printed here.", encoding="utf-8")
    code, log = pc("replace", "mixed", "--pages", "5", "--from", src, "--how", "x")
    check("text for a page without print is named as perhaps invented", code == 0 and "page 5" in log and "without print" in log, log)
    src.write_text("[BLANK PAGE]", encoding="utf-8")
    code, log = pc("replace", "mixed", "--pages", "5", "--from", src, "--how", "x")
    check("[BLANK PAGE] becomes an empty page, without a warning",
          code == 0 and b"BLANK PAGE" not in (book / "full_text.md").read_bytes() and "yourself" not in log, log)


def test_white_paper_and_late_hold(root):
    def edit(doc):
        for n in (3, 6):                                       # a scanner's picture of white paper
            rect = doc[n - 1].rect
            doc.delete_page(n - 1)
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 850, 1100))
            pix.clear_with(250)
            doc.new_page(pno=n - 1, width=rect.width, height=rect.height).insert_image(rect, stream=pix.tobytes("jpeg"))
        doc.new_page(pno=11, width=10000, height=10000).insert_text((100, 400), "Large sheet", fontsize=300)   # 139 inches
    out, book, work = make_book(root, "white", edit)
    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "white", "--user-agreed", "--no-patient-data")
    sent = {int(f.stem[5:]) for f in work.glob("look_*/page_*.txt")}
    check("the scan of white paper counts as good: not sent, not to be redone", code == 1 and not sent & {3, 6} and "to redo" not in log, (sent, log))
    code, log = pc("look", "white", "--hold", "4")
    prompts = [(d / "PROMPT.md").read_text(encoding="utf-8") for d in sorted(work.glob("look_*"))]
    check("a held page is gone from the list in PROMPT.md, too", "holds 4 pages: 1, 2, 5, 7." in prompts[0], prompts[0][:200])
    for d in work.glob("look_*"):
        answer(d, {1, 2, 5})
    pc("look", "white")
    pc("retype", "white")
    pc("look", "white", "--hold", "2")
    code, log = pc("retype", "white")
    left = sorted(f.stem for f in work.glob("type_*/page_*.jpg"))
    check("a page held while others wait to be typed out: the others go on", code == 1 and left == ["page_0001", "page_0005"], (code, left, log))
    src = root / "large.md"
    src.write_text("Large sheet", encoding="utf-8")
    code, log = pc("replace", "white", "--pages", "12", "--from", src, "--how", "x")
    check("replace on a page of 139 inches: exit 0, no traceback", code == 0 and "Traceback" not in log, log[-400:])
    src.write_text("", encoding="utf-8")
    pc("replace", "white", "--pages", "5", "--from", src, "--how", "x")
    pc("replace", "white", "--pages", "5", "--from", src, "--how", "y")
    pc("look", "white")
    check("a printed page that came back empty is looked at again", list(work.glob("look_*/page_0005.txt")))
    md = book / "full_text.md"
    md.write_bytes(md.read_bytes().replace(b"<!-- page 7 -->", b"<!-- page 7 -->\nodd\rline", 1))
    again = ("look", "white", "--user-agreed", "--no-patient-data", "--batches", "9")   # changed text: a new check
    pc(*again)
    before = list(work.glob("look_*/page_0007.txt"))
    for d in work.glob("look_*"):
        answer(d)
    pc(*again)
    check("a lone carriage return in the text: the answer counts", before and not list(work.glob("look_*/page_0007.txt")), before)
    code, log = pc("settle", "white", "--pages", "5", "--as", "good")
    code, log = pc("look", "white")
    check("scans taken for white paper are named and do not count as looked at",
          code == 0 and "taken for blank paper, not sent, nobody compared them: 3, 6" in log and "looked at: 9 (1, 5, 7-13)" in log, (code, log))
    pc("retype", "white", "--pages", "1,5,7-9")
    src.write_text("Text from another tool", encoding="utf-8")
    pc("replace", "white", "--pages", "7", "--from", src, "--how", "x")
    pc("give-up", "white", "--pages", "8")
    pc("settle", "white", "--pages", "9", "--as", "good")
    waiting = sorted(f.stem for f in work.glob("type_*/page_*.jpg"))
    (next(work.glob("type_*")) / "new.md").write_text("".join(f"<!-- page {n} -->\nlate text\n" for n in (1, 5, 7, 8, 9)), encoding="utf-8")
    code, log = pc("retype", "white")
    got = pages_of(book / "full_text.md")
    check("pages dealt with another way leave the queue of retype, and a late result does not overwrite them",
          waiting == ["page_0001", "page_0005"] and code == 0 and b"late text" in got[1] and b"another tool" in got[7]
          and b"could not be read" in got[8] and b"late text" not in got[9], (code, waiting, log))


PATIENT = {2: "病歷號碼：００１２３４５６７", 3: "身分證A123456789", 4: "Patient Name: Test Person", 6: "０９１２－３４５－６７８",
           7: "出生年月日 1950/01/01"}


def test_patient(root):
    def edit(doc):
        for n, line in PATIENT.items():
            doc[n - 1].insert_text((60, 40), line, fontname="china-t", fontsize=11)
    out, book, work = make_book(root, "ward", edit)
    code, log = run("patient_check.py", out, root / "ward.pdf")
    kinds = dict(re.findall(r"page (\d+): looks like (.+)", log))
    check("patient check: each page with its kind, exit 1", code == 1 and {int(k): v.strip() for k, v in kinds.items()} == {
        2: "chart number", 3: "ID number", 4: "name field", 6: "phone number", 7: "date of birth"}, (code, log))
    check("patient check: prints none of the text it found",
          not any(x in log for x in ("1234567", "１２３４", "A1234", "Test Person", "0912", "０９１２", "1950")), log)
    check("patient check: says that it misses some", "always misses" in log and "一定會漏" in log)
    html = out / "_patient_check" / "ward" / "look_yourself.html"
    check("patient check: a page of thumbnails for the user, a complete document",
          html.is_file() and html.read_text(encoding="utf-8").startswith("<!doctype html>")
          and len(list(html.parent.glob("page_*.jpg"))) == 5)
    code, log = run("patient_check.py", out, SAMPLE)
    check("patient check: nothing in the sample, exit 0, and still the warning", code == 0 and "nothing found" in log and "always misses" in log, log)
    code, log = run("patient_check.py", out, root / "gone.pdf")
    check("patient check: a file that is not there: exit 2, no traceback", code == 2 and "Traceback" not in log, log)

    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "ward", "--user-agreed")
    check("look: agreeing to the cost is not an answer to the patient data", code == 3 and not work.exists() and "page 3" in log, (code, log))
    code, log = pc("look", "ward", "--user-agreed", "--hold", "2-4,6,7")
    sent = {int(f.stem[5:]) for f in work.glob("look_*/page_*.jpg")}
    check("look --hold: these pages are never written for a model", code == 1 and sent == {1, 5, *range(8, 13)}, (code, sent, log))
    for args in (("pages", "ward", "--pages", "3"), ("retype", "ward", "--pages", "3")):
        code, log = pc(*args)
        check(f"{args[0]}: refuses a held page, exit 2", code == 2 and "does not want" in log, (code, log))
    code, log = pc("look", "ward", "--hold", "8")
    check("look --hold later: a page that already waited is taken back", not list(work.glob("look_*/page_0008.*")), log)
    for d in work.glob("look_*"):
        answer(d)
    code, log = pc("look", "ward")
    check("the result says how many pages nobody compared, and which",
          code == 0 and "checked, 6 pages not sent and not compared" in log and "2-4, 6-8" in log, (code, log))
    run("convert.py", out, "--batch-dir", root / "nothing")
    run("convert.py", out, root / "ward.pdf")
    check("held pages stay held after a new conversion", pc("pages", "ward", "--pages", "3")[0] == 2)


def test_pc(root):
    code, log = run("pc_check.py", root, "--pages", "600")
    check("pc_check: one of three ways, exit 0", code == 0 and re.search(r"^way: (gpu|cpu-text|online)\s*$", log, re.M), (code, log))
    sys.path.insert(0, str(HERE))
    import pc_check
    for args, want in (((8.0, 32, 100, 12), "gpu"), ((8.0, 32, 20, 12), "cpu-text"), ((6.0, 16, 100, 8), "cpu-text"),
                       ((0, 7.8, 100, 4), "cpu-text"), ((0, 3.9, 100, 4), "online"), ((0, 16, 1, 8), "online")):
        check(f"pc_check: {args} -> {want}", pc_check.way(*args) == want, pc_check.way(*args))
    code, log = run("pc_check.py", root, "--try", SAMPLE)
    check("pc_check --try without an engine: exit 2 and what is missing", code == 2 and "SURYA_VENV_PY" in log, (code, log))
    fake = root / "adapter.py"
    fake.write_text("import json, os, sys, time\ntime.sleep(0.5)\n"
                    "for f in sys.argv[1:]:\n    time.sleep(0.5)\n    print(json.dumps({'fixture': os.path.basename(f), 'blocks': []}))\n",
                    encoding="utf-8")
    code, log = run("pc_check.py", root, "--try", SAMPLE, SURYA_VENV_PY=sys.executable, SURYA_ADAPTER=str(fake))
    m = re.search(r"read: ([\d.]+) s a page", log)
    check("pc_check --try: 3 pages of the book, the start of the engine kept apart, time for all 33",
          code == 0 and m and 0.3 <= float(m[1]) <= 1.2 and "all 33 pages" in log, (code, log))
    code, log = run("pc_check.py", root, "--try", root / "gone.pdf", SURYA_VENV_PY=sys.executable, SURYA_ADAPTER=str(fake))
    check("pc_check --try: a file that is not there: exit 2, no traceback", code == 2 and "Traceback" not in log, log)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(f, root) for f in (test_look, test_blank_and_scan, test_white_paper_and_late_hold, test_patient, test_pc)]
    for j in jobs:
        j.result()

skill = (REPO / "skills" / "textbook-to-md" / "SKILL.md").read_text(encoding="utf-8")
for word in ("page_check.py look", "page_check.py retype", "page_check.py settle", "patient_check.py", "pc_check.py"):
    check(f"the skill names `{word}`", word in skill)

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  {detail}"))
print(f"--- {len(results) - len(fails)} pass, {len(fails)} fail ---")
sys.exit(1 if fails else 0)
