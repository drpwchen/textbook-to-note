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


def convert(out, *args):
    env = {k: v for k, v in os.environ.items()
           if k not in ("SURYA_VENV_PY", "SURYA_ADAPTER", "BOOKS_DIR", "T2N_RUNIN_PAIRS")}
    env.update(OUTPUT_DIR=str(out), T2N_UPDATE_CHECK="0", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-B", str(HERE / "convert.py"), *map(str, args)],
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8", "replace")


def completed(out):
    f = out / "batch_progress.json"
    return json.loads(f.read_text(encoding="utf-8"))["completed"] if f.exists() else "no progress file"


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
    for name, data in (("cut half", whole[:len(whole) // 2]), ("cut end", whole[:-2000]),
                       ("login page", b"<!doctype html><html><body>Please log in</body></html>")):
        (root / "cut" / f"{name}.pdf").write_bytes(data)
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
          all(f"PDF：{n}.pdf" in out for n in ("cut half", "cut end", "login page"))
          and "[SCAN]" not in out and code == 1 and "Traceback" not in out + err, (code, out[-900:]))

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
