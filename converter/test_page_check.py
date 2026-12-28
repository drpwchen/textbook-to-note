#!/usr/bin/env python3
"""page_check.py: picking pages, the record, replacing and giving up pages, and the one-line reminder
of the converters (openspec change page-check-one-sentence). Broken books are made here from the
bundled sample; no model, no OCR engine, no network. Exit 0 all pass, 1 any failure."""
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
MID = range(13, 24)   # pages 13-23, a third of the book
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def run(script, out, *args, **extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("SURYA_VENV_PY", "SURYA_ADAPTER", "BOOKS_DIR", "T2N_PDF_ROOTS", "VAULT_SEARCH_DIR",
                        "INDEXER_SCRIPT", "T2N_RUNIN_PAIRS", "T2N_REQUIRE_SOURCE_PDF")}
    env.update(OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8", **extra)
    p = subprocess.run([sys.executable, "-B", str(HERE / script), *map(str, args)],
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode("utf-8") + p.stderr.decode("utf-8", "replace")


def digits(s):
    return " ".join(f"{(ord(c) * 37 + 11) % 10000:04d}" for c in s if not c.isspace())[:max(8, len(s))]


def make_books(root):
    """good: the sample. digits: pages 13-23 are page images under a layer of number codes.
    scan: page images only."""
    src = pymupdf.open(SAMPLE)
    for name, bad, fn in (("digits", MID, digits), ("scan", range(1, len(src) + 1), None)):
        doc = pymupdf.open()
        for i, page in enumerate(src):
            if i + 1 not in bad:
                doc.insert_pdf(src, from_page=i, to_page=i)
                continue
            new = doc.new_page(width=page.rect.width, height=page.rect.height)
            new.insert_image(new.rect, stream=page.get_pixmap(dpi=50).tobytes("jpeg"))
            for b in page.get_text("dict")["blocks"] if fn else []:
                for ln in b.get("lines", []):
                    text = "".join(s["text"] for s in ln["spans"])
                    if text.strip():
                        new.insert_text((ln["bbox"][0], ln["bbox"][3]), fn(text), fontsize=8, render_mode=3)
        doc.set_toc(src.get_toc())
        (root / name).mkdir()
        doc.save(root / name / f"{name}.pdf", garbage=3, deflate=True)
    (root / "good").mkdir()
    (root / "good" / "good.pdf").write_bytes(SAMPLE.read_bytes())


def pages_of(md):
    parts = re.split(rb"(?m)^<!-- page (\d+) -->\r?\n", md.read_bytes())
    return dict(zip(map(int, parts[1::2]), parts[2::2]))


def numbered(numbers, text="fresh text of page {}"):
    return "".join(f"<!-- page {n} -->\n{text.format(n)}\n" for n in numbers)


def book_text(root):
    return root / "o_pages" / "digits" / "full_text.md"


def chosen(out):
    return [int(x) for x in re.search(r"pages: ([\d, ]+)", out)[1].split(",")]


def test_pages(root):
    out = root / "o_pages"
    code, log = run("convert.py", out, "--batch-dir", root / "digits")
    check("batch: number codes pass the two cheap checks, exit 0, and the book is named as not checked",
          code == 0 and log.count("Not checked against the pages: digits") == 1, log[-400:])
    code, log = run("page_check.py", out, "pages", "digits", "--pages", "3,10-12")
    work = out / "_page_check" / "digits"
    with pymupdf.open(work / "pdf" / "digits_pages.pdf") as d:
        n = d.page_count
    names = sorted(p.name for p in work.glob("page_*"))
    check("pages 3,10-12: 4 images, 4 texts, a 4-page PDF, the numbers, exit 0",
          code == 0 and n == 4 and "3, 10, 11, 12" in log
          and names == sorted(f"page_{p:04d}.{e}" for p in (3, 10, 11, 12) for e in ("png", "txt")), (code, names, log))
    pix = pymupdf.Pixmap(str(work / "page_0003.png"))
    patches = -(-pix.width // 28) * -(-pix.height // 28)
    check("an image is as large as a model takes it in: at most 2,576 px and 4,784 patches of 28 px",
          max(pix.width, pix.height) <= 2576 and 4500 < patches <= 4784, (pix.width, pix.height, patches))
    text = (out / "digits" / "full_text.md").read_bytes()
    lf = lambda b: b.replace(b"\r\n", b"\n").strip()
    check("each text file is that page of full_text.md, with plain line ends",
          all(b"\r" not in (work / f"page_{p:04d}.txt").read_bytes()
              and (work / f"page_{p:04d}.txt").read_bytes().strip() == lf(pages_of(out / "digits" / "full_text.md")[p])
              for p in (3, 10, 11, 12)), (work / "page_0003.txt").read_bytes()[:120])
    (work / "mine.md").write_text("typed by the agent", encoding="utf-8")
    seeds = [run("page_check.py", out, "pages", "digits", "--seed", s, "--pdf-only")[1] for s in range(4)]
    check("any seed: 20 different pages, at least one of the broken 13-23",
          all(len(set(chosen(o))) == 20 and set(chosen(o)) & set(MID) for o in seeds), seeds)
    check("choosing pages changes no text and leaves other files in the folder alone",
          (out / "digits" / "full_text.md").read_bytes() == text and (work / "mine.md").exists())
    check("no judgement in the output", not re.search(r"\b(good|bad|broken|garbled)\b", "".join(seeds)))

    # one page that lost its text
    md = out / "digits" / "full_text.md"
    parts = pages_of(md)
    md.write_bytes(text.replace(parts[7], b"\n", 1))
    lone = [run("page_check.py", out, "pages", "digits", "--seed", s, "--pdf-only")[1] for s in range(3)]
    check("a single page that is empty in the text is always chosen", all(7 in chosen(o) for o in lone), lone)

    # one page of number codes in a book with a dozen nearly empty pages
    long = root / "o_pages" / "long"
    long.mkdir()
    with pymupdf.open() as d:
        for _ in range(60):
            d.new_page()
        d.save(root / "long.pdf")
    prose = [re.sub(rb"<!--.*?-->", b"", p, flags=re.S).decode() for p in pages_of(book_text(root)).values()]
    body = {n: str(n) if n % 5 == 0 and n != 40 else prose[n % 12] for n in range(1, 61)}
    body[40] = digits(prose[3])
    (long / "full_text.md").write_text(f"Source: `{root / 'long.pdf'}`\n" + "".join(
        f"<!-- page {n} -->\n{t}\n" for n, t in body.items()), encoding="utf-8")
    picks = [chosen(run("page_check.py", out, "pages", "long", "--seed", s, "--pdf-only")[1]) for s in range(3)]
    check("nearly empty pages do not crowd out the one page of number codes", all(40 in p for p in picks), picks)

    # 60 images
    for want, rc in (("1-33", 0), ("1-23", 0), ("1", 3)):   # 4 were written above: 37, 60, 61
        code, log = run("page_check.py", out, "pages", "digits", "--pages", want)
        check(f"the 60-image stop: --pages {want} exits {rc}", code == rc, (code, log))
    check("the stop names the count, the limit and the cost, and wrote no image",
          "60" in log and "tokens" in log and len(list(work.glob("*.png"))) == 23, log)
    code, _ = run("page_check.py", out, "pages", "digits", "--pages", "1-33", "--pdf-only")
    check("a PDF for a local engine is not counted", code == 0 and not list(work.glob("*.png")), code)
    code, _ = run("page_check.py", out, "pages", "digits", "--pages", "1", "--user-agreed")
    check("--user-agreed goes on", code == 0, code)

    md.write_bytes(text.replace(b"digits.pdf`", b"gone.pdf`", 1))
    code, log = run("page_check.py", out, "pages", "digits", "--pages", "1")
    check("the source PDF is gone: its path, exit 2", code == 2 and "gone.pdf" in log, (code, log))
    code, log = run("page_check.py", out, "pages", "nothere")
    check("an unknown book: exit 2, no traceback", code == 2 and "Traceback" not in log, (code, log))


def test_repair(root):
    out, book = root / "o_repair", root / "o_repair" / "digits"
    run("convert.py", out, "--batch-dir", root / "digits")
    pc = lambda *a: run("page_check.py", out, *a)
    before = pages_of(book / "full_text.md")
    codes = before[15].split(b"\n")[2].strip()[:40]
    check("(the fixture holds number codes)", re.match(rb"[\d ]{20}", codes), codes)

    for bad, why in (("--looked=none", "no page"), ("--looked=1-5", "fewer than 20 pages")):
        code, log = pc("record", "digits", bad, "--bad", "none")
        check(f"record refuses: {why}", code == 2 and pc("status", "digits")[0] == 1, (code, log))
    code, log = pc("record", "digits", "--looked", "1-20", "--bad", "14")
    check("record refuses a bad page nobody dealt with, and names it", code == 2 and "14" in log, (code, log))

    src = root / "new.md"
    for numbers, why in ((range(1, 11), "10 pages for 11"), ([*range(13, 23), 24], "numbered for other pages")):
        src.write_text(numbered(numbers), encoding="utf-8")
        code, log = pc("replace", "digits", "--pages", "13-23", "--from", src, "--how", "x")
        check(f"replace refuses {why}, nothing written", code == 2 and pages_of(book / "full_text.md") == before, log)
    check("the count error names both counts", "10" in pc("replace", "digits", "--pages", "13-23", "--from",
          (src.write_text(numbered(range(1, 11)), encoding="utf-8"), src)[1], "--how", "x")[1])

    src.write_text(numbered(range(1, 12)), encoding="utf-8")
    code, log = pc("replace", "digits", "--pages", "13-23", "--from", src, "--how", "engine --> B")
    after = pages_of(book / "full_text.md")
    check("replace 13-23: exit 0, k-th page to k-th page, every marker kept",
          code == 0 and list(after) == list(before)
          and all(b"fresh text of page %d" % (p - 12) in after[p] for p in MID), (code, log))
    check("replace: every other page is byte-identical", all(after[p] == before[p] for p in before if p not in MID))
    check("replace: each page says how it was read", all(b"read again: engine" in after[p] for p in MID)
          and after[13].count(b"-->") == 1, after[13][:200])
    split = b"".join(f.read_bytes() for f in book.glob("ch*.md"))
    check("replace: the chapter files carry the new text and none of the old",
          b"fresh text of page 3" in split and codes not in split)
    doubled = root / "doubled.md"   # what Python on Windows writes when the text already had \r\n
    doubled.write_bytes(b"| a | b |\r\r\n|---|---|\r\r\n| 1 | 2 |\r\r\n")
    code, log = pc("replace", "digits", "--pages", "13", "--from", doubled, "--how", "engine --> B")
    got = pages_of(book / "full_text.md")[13]
    check("replace: doubled line ends in the file do not break a table",
          code == 0 and b"| a | b |\n|---|---|\n| 1 | 2 |" in got.replace(b"\r\n", b"\n") and b"\r\r" not in got, (code, got[:200]))
    pc("replace", "digits", "--pages", "13-23", "--from", src, "--how", "engine --> B")
    check("replacing again gives the same text as the first time", pages_of(book / "full_text.md") == after)
    code, log = pc("record", "digits", "--looked", "1-12,24-33", "--bad", "none")
    check("replaced pages have to be looked at again", code == 2 and "13-23" in log, (code, log))
    code, log = pc("record", "digits", "--looked", "1-23", "--bad", "none")
    status = pc("status", "digits")
    check("then the book is checked, exit 0, and the record says what was redone and how",
          code == 0 and status[0] == 0 and status[1].startswith("checked") and "13-23 with engine" in status[1], status)

    code, log = pc("give-up", "digits", "--pages", "40")
    check("give up a page outside the book: exit 2, nothing written",
          code == 2 and pages_of(book / "full_text.md") == after, (code, log))
    code, log = pc("give-up", "digits", "--pages", "13-23")
    full = (book / "full_text.md").read_bytes()
    split = b"".join(f.read_bytes() for f in book.glob("ch*.md"))
    note = "could not be read; see the PDF -->".encode()
    status = pc("status", "digits")
    check("give up 13-23: 11 comments, no old text in the book or its chapters, markers kept",
          code == 0 and full.count(note) == 11 and split.count(note) == 11 and b"fresh text" not in full + split
          and list(pages_of(book / "full_text.md")) == list(before), (code, log))
    check("a checked book stays checked, with its unreadable pages counted",
          status[0] == 0 and status[1].startswith("checked, 11 pages unreadable"), status)

    pdf = root / "digits" / "digits.pdf"
    os.utime(pdf)
    run("convert.py", out, "--batch-dir", root / "digits", "--force")
    code, log = pc("status", "digits")
    check("converted again with a different text: unchecked, exit 1", code == 1 and log.startswith("unchecked"), log)
    pc("give-up", "digits", "--pages", "13-23")
    check("giving up pages does not make an unchecked book checked", pc("status", "digits")[0] == 1)


def test_busy(root):
    """Windows refuses to remove a folder or file that another program has open. The refusal is made here
    by hand, so this runs everywhere; on Windows a real process sits in the folder as well."""
    out, book = root / "o_busy", root / "o_busy" / "good"
    run("convert.py", out, "--batch-dir", root / "good")
    work = out / "_page_check" / "good"
    # argv: kind of call, words its path ends with, how often it is refused, then the command
    refuse = ("import os, runpy, sys\n"
              "call, end, times = sys.argv[1], sys.argv[2], int(sys.argv[3])\n"
              "sys.argv = ['page_check.py'] + sys.argv[4:]\n"
              "sys.path.insert(0, os.getcwd())\n"
              "import page_check, time\n"
              "real, left = getattr(os, call), [times]\n"
              "def busy(path, *a, **k):\n"
              "    if str(a[0] if call == 'replace' else path).endswith(end) and left[0]:\n"
              "        left[0] -= 1\n"
              "        raise PermissionError(13, 'being used by another process', str(path))\n"
              "    return real(path, *a, **k)\n"
              "setattr(os, call, busy)\n"
              "page_check.Path.rmdir = lambda self: os.rmdir(self)\n"
              "page_check.Path.unlink = lambda self, missing_ok=False: os.unlink(self)\n"
              "time.sleep = lambda s: None\n"
              "page_check.main()\n")

    def pc(call, end, times, *args):
        env = dict(os.environ, OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, "-B", "-c", refuse, call, end, str(times), *map(str, args)],
                           capture_output=True, env=env, cwd=HERE, timeout=300)
        return p.returncode, p.stdout.decode("utf-8") + p.stderr.decode("utf-8", "replace")

    pc("rmdir", "-", 0, "pages", "good", "--pages", "1-20")
    code, log = pc("rmdir", "pdf", 999, "pages", "good", "--pages", "30,31")
    check("pages: a folder that stays in use does not matter, exit 0, only the new images are there",
          code == 0 and sorted(p.name for p in work.glob("*.png")) == ["page_0030.png", "page_0031.png"], (code, log[-300:]))
    code, log = pc("unlink", "page_0030.png", 2, "pages", "good", "--pages", "3")
    check("pages: an image that is in use for a moment is tried again",
          code == 0 and [p.name for p in work.glob("*.png")] == ["page_0003.png"], (code, log[-300:]))
    code, log = pc("unlink", "page_0003.png", 999, "pages", "good", "--pages", "4")
    check("pages: an image that stays open is named in one line, exit 2, no traceback",
          code == 2 and "page_0003.png" in log and "Traceback" not in log and not (work / "page_0004.png").exists(),
          (code, log[-300:]))
    code, log = pc("replace", "_page_check.json", 2, "record", "good", "--looked", "1-20", "--bad", "none")
    check("record: a record that is in use for a moment is tried again", code == 0 and not work.exists(), (code, log[-300:]))
    for call, end in (("rmdir", "pdf"), ("unlink", ".png")):
        pc("rmdir", "-", 0, "pages", "good", "--pages", "3")
        code, log = pc(call, end, 999, "record", "good", "--looked", "1-20", "--bad", "none")
        check(f"record: leftovers that stay in use ({call}) are left there, the book is checked, exit 0",
              code == 0 and log.startswith("checked") and work.exists(), (code, log[-300:]))

    if sys.platform == "win32":
        run("page_check.py", out, "pages", "good", "--pages", "3")
        sit = subprocess.Popen([sys.executable, "-c", "print('in', flush=True); input()"], cwd=work / "pdf",
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        sit.stdout.readline()
        try:
            for args in (("pages", "good", "--pages", "30,31"), ("record", "good", "--looked", "1-20", "--bad", "none")):
                code, log = run("page_check.py", out, *args)
                check(f"{args[0]}: another process sits in the folder: exit 0, no traceback",
                      code == 0 and "Traceback" not in log, (code, log[-300:]))
        finally:
            sit.communicate(b"\n")


def test_reminder(root):
    out, corpus = root / "o_remind", root / "corpus"
    code, log = run("convert.py", out, root / "good" / "good.pdf")
    check("single file: named as not checked, exit 0", code == 0 and "Not checked against the pages: good" in log, log[-300:])
    code, log = run("post_convert.py", out, "--resplit-only", "--corpus", corpus, T2N_PDF_ROOTS=str(root / "good"))
    check("post_convert: into the library, named once as not checked",
          log.count("Not checked against the pages: good") == 1, (code, log[-500:]))
    args = ("--resplit", out, "--out", root / "corpus2", "--pdf-root", root / "good")
    code, log = run("convert.py", out, *args)
    check("--resplit: the unchecked book is in the library and named, exit 0",
          code == 0 and log.count("Not checked against the pages: good") == 1
          and (root / "corpus2" / "good" / "_manifest.json").exists(), (code, log[-400:]))
    code, log = run("convert.py", out, *args)
    check("--resplit: a book that was already in the library is not named", "Not checked" not in log, log)
    full = (out / "good" / "full_text.md").read_bytes()
    code, log = run("page_check.py", out, "record", "good", "--looked", "1-20", "--bad", "none")
    check("record alone does not touch the text", code == 0 and (out / "good" / "full_text.md").read_bytes() == full, log)
    code, log = run("convert.py", out, *args, "--force")
    check("--resplit: a checked book is not named, and its record stays out of the library",
          "Not checked" not in log and not list((root / "corpus2").rglob("_page_check*")), log[-300:])
    code, log = run("page_check.py", out, "status")
    check("status without a book: exit 0 when every book is checked", code == 0 and "0 of 1" in log, log)

    epub = root / "o_epub" / "novel"
    epub.mkdir(parents=True)
    (epub / "full_text.md").write_text("# novel\n\n<!-- SOURCE: epub -->\n\ntext\n", encoding="utf-8")
    code, log = run("page_check.py", root / "o_epub", "status", "novel")
    check("an EPUB has no pages to check: exit 0, not listed",
          code == 0 and "no pages to check" in log and "0 of 1" in run("page_check.py", root / "o_epub", "status")[1], log)
    sys.path.insert(0, str(HERE))
    import contextlib
    import io
    import page_check
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        page_check.remind([f"book{i}" for i in range(12)])
    check("12 unchecked books: one line, ten names and a count",
          buf.getvalue().count("\n") == 1 and "book9" in buf.getvalue() and "book10" not in buf.getvalue()
          and "(+2)" in buf.getvalue(), buf.getvalue())


def test_scan(root):
    out = root / "o_scan"
    code, log = run("convert.py", out, "--batch-dir", root / "scan")
    check("a scan without an engine: exit 1, the three ways out in order, not named as unchecked",
          code == 1 and 0 < log.find("電子版 PDF") < log.find("本機辨識") < log.find("Claude 直接讀")
          and 0 < log.find("can be selected") < log.find("OCR on this computer") < log.find("Claude read")
          and "Not checked against" not in log, log[-900:])
    # the model's way: empty pages first, then its text in their place
    run("convert.py", out, root / "scan" / "scan.pdf")
    src = root / "typed.md"
    src.write_text(numbered(range(1, 34)), encoding="utf-8")
    code, log = run("page_check.py", out, "replace", "scan", "--pages", "1-33", "--from", src, "--how", "Claude")
    code2, log2 = run("page_check.py", out, "record", "scan", "--looked", "1-12", "--bad", "none")
    check("a scan typed out by a model becomes a checked book with chapters",
          code == code2 == 0 and list((out / "scan").glob("ch*.md")), (log, log2))


def test_rapidocr_adapter(root):
    # a stand-in for the engine: talks on stdout, reports the size it was given as one box
    fake = root / "fake"
    fake.mkdir()
    (fake / "rapidocr.py").write_text(
        "from types import SimpleNamespace as N\n"
        "class RapidOCR:\n"
        "    def __call__(self, im):\n"
        "        print('engine chatter')\n"
        "        h, w = im.shape[:2]\n"
        "        if im.max() == 0: return N(boxes=None, txts=None)\n"
        "        return N(boxes=[[(0, 0), (w, 0), (w, h), (0, h)]], txts=[f'{max(w, h)} px 字'])\n", encoding="utf-8")
    for name, size, value in (("p0001.png", (2550, 3300), 255), ("p0002.png", (600, 800), 255), ("p0003.png", (60, 80), 0)):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, *size))
        pix.clear_with(value)
        pix.save(root / name)
    p = subprocess.run([sys.executable, "-B", str(HERE / "rapidocr_adapter.py"), *(str(root / f"p000{i}.png") for i in (1, 2, 3))],
                       capture_output=True, env=dict(os.environ, PYTHONPATH=str(fake)), timeout=120)
    lines = [json.loads(x) for x in p.stdout.decode("utf-8").splitlines()] if p.returncode == 0 else []
    check("rapidocr adapter: one JSON line per image, nothing else on stdout, a blank page included",
          [x["fixture"] for x in lines] == ["p0001.png", "p0002.png", "p0003.png"] and lines[2]["blocks"] == [],
          (p.returncode, p.stdout[:300], p.stderr[-300:]))
    check("rapidocr adapter: a large image is shrunk to 2,000 px and its boxes are scaled back",
          lines and lines[0]["blocks"][0]["text"] == "2000 px 字"
          and all(abs(a - b) < 3 for a, b in zip(lines[0]["blocks"][0]["bbox"], (0, 0, 2550, 3300)))
          and lines[1]["blocks"][0] == {"text": "800 px 字", "bbox": [0, 0, 600, 800]}, lines)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    make_books(root)
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(f, root) for f in (test_pages, test_repair, test_busy, test_reminder, test_scan, test_rapidocr_adapter)]
    for j in jobs:
        j.result()

# What the documents send an agent to exists.
skill = (REPO / "skills" / "textbook-to-md" / "SKILL.md").read_text(encoding="utf-8")
help_ = run("page_check.py", REPO, "--help")[1]
for cmd in ("pages", "record", "status", "replace", "give-up"):
    check(f"the skill names `page_check.py {cmd}` and it exists", f"page_check.py {cmd}" in skill and cmd in help_)

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  {detail}"))
print(f"--- {len(results) - len(fails)} pass, {len(fails)} fail ---")
sys.exit(1 if fails else 0)
