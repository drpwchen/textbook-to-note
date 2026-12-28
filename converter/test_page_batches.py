#!/usr/bin/env python3
"""How many pages go into one folder of `look` and `retype` (page_check.py), which pages are cut into parts, and which
files are searched for patient data. The PDFs are made here; no model, no network. Exit 0 all pass, 1 any failure."""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import page_check  # noqa: E402
import page_prompts  # noqa: E402

results = []
WORDS = ("The patient lifts the arm slowly while the examiner holds the scapula and notes the angle at which pain "
         "begins, because an early arc of pain points to the tendon and a late one to the joint above it. ") * 60
SMALL, A4, SPREAD, A3 = (360, 540), (595, 842), (1190, 842), (842, 1191)


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def add(doc, size, pt, columns=1, chars=None):
    """A page of running text in `pt` points; `chars`: stop there, otherwise the page is full."""
    w, h = size
    page, m, words = doc.new_page(width=w, height=h), 40, WORDS.split()
    col, at, left = (w - 2 * m - 16 * (columns - 1)) / columns, 0, chars or 10 ** 9
    for c in range(columns):
        y = m + pt
        while y < h - m and left > 0:
            line = ""
            while pymupdf.get_text_length(line + words[at % len(words)], fontsize=pt) < col - 4:
                line += words[at % len(words)] + " "
                at += 1
            page.insert_text((m + c * (col + 16), y), line, fontsize=pt)
            left -= len(line)
            y += pt * 1.25
    return page


def run(script, out, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("SURYA_VENV_PY", "SURYA_ADAPTER", "T2N_PDF_ROOTS", "BOOKS_DIR")}
    env.update(OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-B", str(HERE / script), *map(str, args)], capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode("utf-8") + p.stderr.decode("utf-8", "replace")


def convert(root, name, pages, edit=None):
    """A converted book of `pages`, each (size, points, columns[, characters])."""
    out = root / f"o_{name}"
    with pymupdf.open() as doc:
        for spec in pages:
            add(doc, *spec)
        if edit:
            edit(doc)
        doc.save(root / f"{name}.pdf")
    code, log = run("convert.py", out, root / f"{name}.pdf")
    assert code == 0, log
    return out, out / "_page_check" / name


def folders(work, kind):
    return [sorted(int(f.stem[5:]) for f in d.glob("page_*.jpg")) for d in sorted(work.glob(f"{kind}_*"))]


SHAPES = {  # name: (pages, folders of look, folders of retype)
    "small": ([(SMALL, 13, 1)] * 16, [7, 7, 2], [10, 6]),
    "usual": ([(A4, 10.5, 1, 5300)] * 12, [5, 5, 2], [10, 2]),
    "dense": ([(A4, 8, 2)] * 12, None, None),
}


def test_shapes(root, name):
    pages, look, retype = SHAPES[name]
    out, work = convert(root, name, pages)
    code, log = run("page_check.py", out, "look", name, "--kind", "book", "--user-agreed", "--batches", "9")
    got = [len(f) for f in folders(work, "look")]
    run("page_check.py", out, "retype", name, "--pages", f"1-{len(pages)}", "--batches", "9")
    typed = [len(f) for f in folders(work, "type")]
    parts = list(work.glob("*/part_*"))
    if look:
        check(f"{name}: folders of {look} to look at, {retype} to type out", (got, typed) == (look, retype), (got, typed, log))
    else:
        check("two columns of small type: 2 or 3 pages to look at, fewer than 10 to type out, nothing lost",
              max(got) in (2, 3) and max(typed) < 10 and sum(got) == sum(typed) == 12, (got, typed, log))
    check(f"{name}: no page is cut into parts", not parts, parts)


def test_mixed(root):
    """Ordinary pages, a spread, small pages, an A3 sheet in small type; page 8 is an A3 sheet with large type."""
    usual, light = (A4, 10.5, 1, 5300), (SMALL, 13, 1)
    out, work = convert(root, "mixed", [usual, usual, (SPREAD, 8, 4), light, light, (A3, 8, 3), usual, (A3, 22, 1), usual])
    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "mixed", "--kind", "book")
    check("cost: names the pages that are sent in parts", code == 3 and "2 of 9 pages tried have to be sent in parts" in log, log)
    pc("look", "mixed", "--user-agreed", "--batches", "2")
    check("two folders asked for, two written", folders(work, "look") == [[1, 2], [3]], folders(work, "look"))
    pc("look", "mixed", "--batches", "9")
    got = folders(work, "look")
    check("mixed sizes: the order stays, the spread and the small print are alone, a large sheet with large type is not",
          got == [[1, 2], [3], [4, 5], [6], [7, 8, 9]], got)
    parts = {f.name for f in work.glob("look_*/part_*.jpg")}
    check("only these two are cut; the image of the whole page is there as well",
          {n[5:9] for n in parts} == {"0003", "0006"} and (work / "look_002" / "page_0003.jpg").is_file(), parts)
    prompts = [(work / f"look_{i:03d}" / "PROMPT.md").read_text(encoding="utf-8") for i in (1, 2)]
    check("PROMPT.md speaks of parts only where there are some", "part_NNNN_1.jpg" in prompts[1] and "part_" not in prompts[0])
    with pymupdf.open(root / "mixed.pdf") as doc:
        for n in (3, 6):
            whole = page_check.line_height(page_check.picture(doc[n - 1]))
            boxes = page_check.cut(doc[n - 1], whole)
            lines = [page_check.line_height(page_check.picture(doc[n - 1], b)) for b in boxes]
            check(f"page {n}: print too small on one image, large enough on every part", whole < 16 <= min(lines, default=0), (whole, lines))
            words = {w[:5] for w in doc[n - 1].get_text("words")}
            whole_on = {w for w in words if any(b.contains(pymupdf.Rect(w[:4])) for b in boxes)}
            check(f"page {n}: every word stands whole on a part", words == whole_on, len(words - whole_on))
            if n == 3:
                check("a spread is cut at the fold", len(boxes) == 2 and boxes[0].y1 == boxes[1].y1, boxes)
    code, log = pc("look", "mixed", "--hold", "3")
    check("a page taken back takes its parts along", not list(work.glob("look_*/*_0003*")), log)
    folder = next(work.glob("look_*/page_0006.jpg")).parent
    (folder / "answer_0006.json").write_text('{"errors": [], "verdict": "ok"}', encoding="utf-8")
    pc("look", "mixed", "--batches", "9")
    check("an answered page takes its parts along, nothing of it is left", not list(folder.glob("*_0006*")))
    pc("retype", "mixed", "--pages", "6-7", "--batches", "9")
    d = next(work.glob("type_*/page_0006.jpg")).parent
    check("typing out: the same parts, alone in a folder", folders(work, "type") == [[6], [7]] and list(d.glob("part_0006_*.jpg"))
          and "written one time" in (d / "PROMPT.md").read_text(encoding="utf-8"), folders(work, "type"))
    (d / "new.md").write_text("<!-- page 6 -->\nnew text\n", encoding="utf-8")
    pc("retype", "mixed")
    check("typed out: no part is left behind", not list(work.glob("type_*/*_0006*")))
    pc("pages", "mixed", "--pages", "1,6")
    check("`pages` cuts the same page", {f.name[:9] for f in work.glob("part_*.png")} == {"part_0006"})
    pc("pages", "mixed", "--pages", "1")
    check("and clears the parts the next time", not list(work.glob("part_*.png")))


def test_scan(root):
    """The same spread as a picture without any text: measured on the image, not on type sizes."""
    with pymupdf.open() as doc:
        page = add(doc, SPREAD, 8, 4)
        for size, big in ((SPREAD, 1), (SPREAD, 4)):                # the size of the sheet in the file must not matter
            new = doc.new_page(width=size[0] * big, height=size[1] * big)
            new.insert_image(new.rect, stream=doc[0].get_pixmap(dpi=300).tobytes("jpeg"))
        found = [len(page_check.cut(p, page_check.line_height(page_check.picture(p)))) for p in doc]
        check("a scanned spread is cut like the printed one, also on a sheet of 66 inches", found == [2, 2, 2], found)
        empty = doc.new_page(width=842, height=1191)
        check("an empty sheet is not cut", page_check.cut(empty, page_check.line_height(page_check.picture(empty))) == [])


def test_rule():
    b = lambda sizes, kind="look": page_check.next_batch(list(range(1, len(sizes) + 1)), lambda p: sizes[p - 1], kind)
    check("rule: a page above the limit is still handed out, alone", b([(9000, 0), (10, 0)]) == [1])
    check("rule: never more than 7 to look at or 10 to type out", len(b([(1, 0)] * 30)) == 7 and len(b([(1, 0)] * 30, "type")) == 10)
    check("rule: Chinese characters weigh four times as much as letters",
          page_check.load("肩關節 外展，九十度") == 10 - 1 and page_check.load("abcd efgh") == 2, page_check.load("肩關節 外展，九十度"))
    p = page_prompts.look_batch([1, 2])
    check("the measured instruction is unchanged for whole pages", p.endswith('{"errors": [], "verdict": "ok"}\n') and "enlarged" not in p)


FRONT = "Copyright 2024 by Example Press. All rights reserved.\nISBN 978-0-00-000000-2"


def test_kind(root):
    """Who is asked about patient data. Every name and number is invented."""
    def pdf(name, size, front, n=120, scan=False):
        with pymupdf.open() as doc:
            for i in range(n):
                page = doc.new_page(width=size[0], height=size[1])
                if scan:
                    page.insert_image(page.rect, stream=PIC)
                page.insert_text((60, 80), front if i == 3 else "MRN 0012345" if i == 60 else f"Text of page {i + 1}, long enough to count.")
            doc.save(root / f"{name}.pdf")
        return root / f"{name}.pdf"
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 85))
    pix.clear_with(240)
    PIC = pix.tobytes("jpeg")
    out = root / "o_kind"
    out.mkdir()
    for name, file, extra, want in (
            ("a published book: ISBN and imprint in front", pdf("book", A4, FRONT), (), 0),
            ("the same file, --kind other", root / "book.pdf", ("--kind", "other"), 1),
            ("no imprint: nobody can place it", pdf("handout", A4, "Rehabilitation course"), (), 1),
            ("an ISBN without an imprint", pdf("quoted", A4, "Further reading: ISBN 978-0-00-000000-2"), (), 1),
            ("slides, even with an imprint", pdf("slides", (960, 540), FRONT), (), 1),
            ("a scan, even with an imprint", pdf("scan", A4, FRONT, scan=True), (), 1),
            ("a short file, even with an imprint", pdf("short", A4, FRONT, 70), (), 1)):
        code, log = run("patient_check.py", out, file, *extra)
        check(f"patient check, {name}: {'not searched' if want == 0 else 'searched'}",
              code == want and ("page 61: looks like chart number" in log) == (want == 1)
              and ("not searched for patient data" in log) == (want == 0), (code, log))
    for name in ("book", "handout"):
        run("convert.py", out, root / f"{name}.pdf")
    pc = lambda *a: run("page_check.py", out, *a)
    code, log = pc("look", "book")
    check("look, a published book: one question, the cost, no word about pages to leave out",
          code == 3 and "not searched for patient data" in log and "--hold" not in log and "一定會漏" not in log
          and "有疑慮" not in log and "US$" in log, log)
    check("look, a published book: the yes to the cost is enough", pc("look", "book", "--user-agreed")[0] == 1)
    code, log = pc("look", "book", "--kind", "other")
    check("look, --kind other later: searched after all, asked again", code == 3 and "page 61" in log, (code, log))
    code, log = pc("look", "handout", "--user-agreed")
    check("look, a file nobody can place: searched, and the pages need an answer", code == 3 and "page 61" in log and "有疑慮" in log
          and not (out / "_page_check" / "handout").exists(), (code, log))
    code, log = pc("look", "handout", "--kind", "book")
    check("look, the user says it is a published book: not searched", code == 3 and "the user says so" in log and "page 61" not in log, log)
    code, log = pc("look", "handout", "--user-agreed")
    check("and that is remembered", code == 1, (code, log))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    jobs = [(test_shapes, root, n) for n in SHAPES] + [(test_mixed, root), (test_kind, root)]
    with ThreadPoolExecutor(4) as ex:
        running = [ex.submit(*j) for j in jobs]
    for f, *args in ((test_scan, root), (test_rule,)):
        f(*args)
    for j in running:
        j.result()

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  {detail}"))
print(f"--- {len(results) - len(fails)} pass, {len(fails)} fail ---")
sys.exit(1 if fails else 0)
