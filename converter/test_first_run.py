#!/usr/bin/env python3
"""What a first-time user meets: wrong input is named in one line, one bad book does not stop the
others, the glossary option works, and the README's commands are the ones that exist
(openspec change first-run-readiness). Uses the bundled sample; exit 0 all pass, 1 any failure."""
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


def convert(out, *args, **extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("SURYA_VENV_PY", "SURYA_ADAPTER", "BOOKS_DIR", "T2N_RUNIN_PAIRS")}
    env.update(OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8", **extra)
    p = subprocess.run([sys.executable, "-B", str(HERE / "convert.py"), *map(str, args)],
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8", "replace")


def completed(out):
    f = out / "batch_progress.json"
    return json.loads(f.read_text(encoding="utf-8"))["completed"] if f.exists() else "no progress file"


def hand_pdf(streams, table_first=False):
    """A PDF written by hand, so page 2's objects sit at the end and can be cut off. A page whose
    stream is None has no /Contents. `table_first` puts the xref table at the top, as a linearized
    file does, so pdfplumber still opens what is left after a cut."""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>",
            3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"}
    kids, n = [], 4
    for text in streams:
        ref = b""
        kids.append(n)
        if text is not None:
            ref = b" /Contents %d 0 R" % (n + 1)
            body = b"BT /F1 12 Tf 14 TL 72 720 Td " + (b"(" + text + b") Tj T* ") * 30 + b"ET"
            objs[n + 1] = b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body)
        objs[n] = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                   b"/Resources << /Font << /F1 3 0 R >> >>%s >>" % ref)
        n += 2
    objs[2] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(kids), b" ".join(b"%d 0 R" % k for k in kids))
    head, size = b"%PDF-1.7\n", max(objs) + 1

    def table(at, offset):
        rows = b"".join(b"%010d 00000 n \n" % at[i] if i in at else b"0000000000 65535 f \n"
                        for i in range(1, size))
        return (b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R >>\n"
                b"startxref\n%d\n%%%%EOF\n" % (size, rows, size, offset))

    pos = len(head) + (len(table(dict.fromkeys(objs, 0), len(head))) if table_first else 0)
    body, at = bytearray(), {}
    for num in sorted(objs):
        at[num] = pos + len(body)
        body += b"%d 0 obj\n%s\nendobj\n" % (num, objs[num])
    xref = len(head) if table_first else pos + len(body)
    out = head + table(at, xref) + body if table_first else head + body + table(at, xref)
    return bytes(out), at, xref


def make_inputs(root):
    for d in ("mixed", "empty", "retry"):
        (root / d).mkdir()
    src = pymupdf.open(SAMPLE)
    scan = pymupdf.open()
    for i in range(3):
        page = scan.new_page(width=612, height=792)
        page.insert_image(page.rect, pixmap=src[i + 3].get_pixmap(dpi=50))
    scan.save(root / "mixed" / "a scan.pdf")
    src.save(root / "mixed" / "b locked.pdf", encryption=pymupdf.PDF_ENCRYPT_AES_256,
             user_pw="x", owner_pw="y")
    (root / "mixed" / "c broken.pdf").write_bytes(b"not a pdf")
    whole = SAMPLE.read_bytes()
    (root / "cut").mkdir()
    with pymupdf.open(str(SAMPLE)) as packed_doc:
        packed = packed_doc.tobytes(garbage=3, deflate=True, use_objstms=1)
    for name, data in (("cut half", whole[:len(whole) // 2]), ("cut packed", packed[:len(packed) // 2]), ("cut end", whole[:-2000]), ("cut start", whole[:len(whole) * 3 // 100]),
                       ("login page", b"<!doctype html><html><body>Please log in</body></html>")):
        (root / "cut" / f"{name}.pdf").write_bytes(data)
    two, at, _ = hand_pdf([b"first page " * 8, b"second page " * 8], table_first=True)
    (root / "pages").mkdir()
    (root / "pages" / "cut page.pdf").write_bytes(two[:at[6]])         # page 2 and its text gone
    (root / "pages" / "cut text.pdf").write_bytes(two[:at[7]])         # page 2 there, its text gone
    blank, _, xref = hand_pdf([b"first page " * 8, None])
    (root / "blank").mkdir()
    (root / "blank" / "blank page.pdf").write_bytes(
        blank.replace(b"startxref\n%d" % xref, b"startxref\n%d" % (xref + 7)))
    (root / "mixed" / "d sample.pdf").write_bytes(SAMPLE.read_bytes())
    (root / "notes.docx").write_bytes(b"x")
    (root / "empty" / "handout.docx").write_bytes(b"x")
    (root / "retry" / "book.epub").write_bytes(b"not an epub")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    make_inputs(root)
    mixed = root / "mixed"
    runs = {
        "missing": ["nothere.pdf"], "folder": [mixed], "docx": [root / "notes.docx"],
        "locked": [mixed / "b locked.pdf"], "broken": [mixed / "c broken.pdf"],
        "scan": [mixed / "a scan.pdf"], "nodir": ["--batch-dir", root / "nothere"],
        "empty": ["--batch-dir", root / "empty"], "retry": ["--batch-dir", root / "retry"],
        "cut": ["--batch-dir", root / "cut"], "cut1": [root / "cut" / "cut end.pdf"],
        "batch": ["--batch-dir", mixed, "--glossary-pairs"],
        "pages": ["--batch-dir", root / "pages"], "blank": ["--batch-dir", root / "blank"],
    }
    with ThreadPoolExecutor(4) as ex:
        got = dict(zip(runs, ex.map(lambda k: convert(root / ("out_" + k), *runs[k]), runs)))

    for key, words, rc in (("missing", ("找不到檔案", "File not found"), 1),
                           ("folder", ("--batch-dir",), 1),
                           ("docx", ("只能轉 PDF 和 EPUB", "Only PDF and EPUB"), 1),
                           ("locked", ("有密碼保護", "password-protected"), 1),
                           ("broken", ("沒下載完整", "incompletely downloaded"), 1),
                           ("nodir", ("找不到資料夾", "Folder not found"), 2),
                           ("empty", ("沒有 PDF 或 EPUB", "No PDF or EPUB", "handout.docx", "另存成 PDF"), 0),
                           ("scan", ("[WARN]", "掃描檔"), 0)):
        code, out, err = got[key]
        check(f"{key}: says what is wrong, exit {rc}, no traceback",
              all(w in out for w in words) and code == rc and "Traceback" not in out + err,
              (code, out[-300:], err[-300:]))

    code, out, err = got["cut1"]
    check("a download cut off near its end: said so, exit 1, no traceback",
          "沒下載完整" in out and code == 1 and "Traceback" not in out + err, (code, out[-300:], err[-300:]))
    code, out, err = got["cut"]
    check("batch: cut-off downloads and a web page named .pdf are called damaged, never a scan",
          all(f"PDF：{n}.pdf" in out for n in ("cut half", "cut packed", "cut end", "cut start", "login page"))
          and "[SCAN]" not in out and code == 1 and "Traceback" not in out + err, (code, out[-900:]))

    code, out, err = got["pages"]
    check("batch: a cut-off file that still shows its page count is called damaged",
          all(f"PDF：{n}.pdf" in out for n in ("cut page", "cut text")) and "Converted: 0" in out
          and code == 1 and "Traceback" not in out + err, (code, out[-900:]))
    code, out, err = got["blank"]
    check("batch: a repaired but complete file with a blank page is still converted",
          "Converted: 1" in out and code == 0, (code, out[-600:], err[-300:]))

    code, out, err = got["batch"]
    book = root / "out_batch" / "d sample"
    check("batch: scan, locked and broken files first, the good book is still converted",
          (book / "full_text.md").exists() and "Converted: 1" in out, (out[-600:], err[-300:]))
    check("batch: exit 1 and no traceback", code == 1 and "Traceback" not in out + err, (code, err[-300:]))
    check("batch: the scan is explained, the locked and broken files are not called scans",
          out.count("[SCAN]") >= 1 and "[SCAN] b locked" not in out and "[SCAN] c broken" not in out
          and "換成可以選取文字的電子版" in out, out[:900])
    done = completed(root / "out_batch")
    check("batch: only the converted book is recorded as completed", done == ["d sample.pdf"], done)

    text = (book / "full_text.md").read_text(encoding="utf-8") if (book / "full_text.md").exists() else ""
    pairs = re.findall(r"(?m)^\*\*[^*]+\*\* \S", text)
    check("--glossary-pairs: the sample's 70 entries are paired", len(pairs) == 70, len(pairs))
    check("--glossary-pairs: the heading is above the first entry",
          0 < text.find("KEY TERMS") < text.find("**abdominopelvic cavity**"))
    before = "".join(f.read_text(encoding="utf-8") for f in book.glob("ch08_*.md"))
    check("--glossary-pairs: no entry is filed under the section before",
          before and not re.search(r"(?m)^\*\*[^*]+\*\* \S", before))

    code, out, _ = got["retry"]
    done = completed(root / "out_retry")
    check("a book that failed is not recorded as completed", "[ERR]" in out and done == [], (out[-300:], done))
    check("a batch with a book that failed exits 1", code == 1, (code, out[-300:]))

    # An OCR engine that dies part-way: both runs must try the scan.
    (root / "ocr").mkdir()
    (root / "ocr" / "scan.pdf").write_bytes((mixed / "a scan.pdf").read_bytes())
    (root / "bad_adapter.py").write_text("import sys; sys.exit('CUDA out of memory')\n", encoding="utf-8")
    ocr = {"SURYA_VENV_PY": sys.executable, "SURYA_ADAPTER": str(root / "bad_adapter.py")}
    first, second = (convert(root / "out_ocr", "--batch-dir", root / "ocr", **ocr)[1] for _ in range(2))
    done = completed(root / "out_ocr")
    check("a book whose OCR failed is not recorded as completed, and is tried again",
          all("surya OCR failed" in o for o in (first, second)) and done == [], (second[-300:], done))

    # An OCR engine does not excuse a cut-off file whose text layer is read without it.
    code, out, err = convert(root / "out_pages_ocr", "--batch-dir", root / "pages", **ocr)
    check("batch: with OCR set up, a cut-off file that keeps a text layer is still called damaged",
          all(f"PDF：{n}.pdf" in out for n in ("cut page", "cut text")) and "Converted: 0" in out
          and code == 1 and "Traceback" not in out + err, (code, out[-900:]))
    out = convert(root / "out_pages_force", "--batch-dir", root / "pages", "--force-surya", **ocr)[1]
    check("batch: --force-surya still hands a cut-off file to OCR",
          out.count("[FORCE-SURYA]") == 2 and "沒下載完整" not in out, out[-900:])

    # A chapter split that fails after full_text.md was written: the next run finishes the book.
    (root / "split").mkdir()
    (root / "split" / "book.pdf").write_bytes(SAMPLE.read_bytes())
    os.utime(root / "split" / "book.pdf", (1e9, 1e9))
    boom = ("import sys; sys.path.insert(0, sys.argv[1]); import convert as c\n"
            "def locked(*a, **k): raise PermissionError('chapter file is open')\n"
            "c.split_into_chapters = locked; c.batch_dir_convert(c.Path(sys.argv[2]))\n")
    env = dict(os.environ, OUTPUT_DIR=str(root / "out_split"), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-B", "-c", boom, str(HERE), str(root / "split")],
                       capture_output=True, env=env, timeout=300)
    first = p.stdout.decode("utf-8", "replace")
    code, out, _ = convert(root / "out_split", "--batch-dir", root / "split")
    chapters = list((root / "out_split" / "book").glob("ch*.md"))
    check("a book whose chapter split failed is converted again on the next run",
          "chapter file is open" in first and "Converted: 1" in out and chapters
          and completed(root / "out_split") == ["book.pdf"], (first[-200:], out[-300:], len(chapters)))
    code, out, _ = convert(root / "out_split", "--batch-dir", root / "split")
    check("a finished book is still skipped afterwards", "Found 0 PDFs" in out, out[-200:])


# The two READMEs carry the same commands, and what they name exists.
def blocks(name):
    return [b.strip().replace("   ", "") for b in
            re.findall(r"```(?:powershell|bash)\n(.*?)```", (REPO / name).read_text(encoding="utf-8"), re.S)
            if ".venv" in b]


zh, en = blocks("README.zh-TW.md"), blocks("README.md")
check("README: both languages give the same beginner commands", zh == en and len(zh) == 6, (len(zh), len(en)))
for path in sorted(set(re.findall(r"(?:converter|examples|figures|workflows)/[\w./-]+\w", "\n".join(zh)))):
    check(f"README: {path} exists", (REPO / path).exists())
check("README: every Windows command has its Mac counterpart",
      [b.replace(".venv\\Scripts\\", ".venv/bin/").replace("py -m venv", "python3 -m venv") for b in zh[::2]]
      == zh[1::2], zh)

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  {detail}"))
print(f"--- {len(results) - len(fails)} pass, {len(fails)} fail ---")
sys.exit(1 if fails else 0)
