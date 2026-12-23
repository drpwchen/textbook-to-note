"""test_release_hardening.py — the 1.0 hardening behaviours (openspec change release-1-hardening).

  1. Python-version guard: every user-run CLI stops with one line and exit 2 on Python < 3.10,
     before anything that needs 3.10 is evaluated. Checked statically here (the guard is the
     first statement after the docstring / `from __future__`); with T2N_TEST_OLD_PYTHON pointing
     at a 3.9 interpreter, each CLI is also run under it.
  2. Non-UTF-8 stdout: the CLIs print "?" for a marker the console cannot encode instead of
     crashing (PYTHONUTF8=0, PYTHONIOENCODING=cp1252); on a UTF-8 stdout the bytes are unchanged.
  3. `--batch-dir` finds `.PDF` (any case) and skips AppleDouble `._*` files.
  4. Windows junctions are recognised on Python 3.10/3.11 (no `Path.is_junction`).
  5. "Figure 1.4 and Figure 1.5" is two references, not "Figure 1.4 and F" + "igure 1.5".

  python converter/test_release_hardening.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import ast
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import convert as cv  # noqa: E402
import resplit as rs  # noqa: E402

SAMPLE = ROOT / "examples" / "sample" / "OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf"
GUARD_LINE = "textbook-to-note needs Python 3.10 or newer (this is {})"
# every CLI a doc tells the user (or the user's agent) to run; surya_adapter.py and
# docling_tables.py run inside the OCR / Docling engine venvs and are deliberately not here
CLIS = [
    "converter/convert.py", "converter/post_convert.py", "converter/split_manifest.py",
    "converter/chapter_check.py", "converter/expand_ligatures.py",
    "converter/reading_order_check.py", "converter/rename_books.py",
    "converter/scan_fix_negatives.py", "converter/scan_table_pass.py",
    "converter/strip_fake_tables.py", "converter/triage_report.py",
    "figures/figure_remap.py", "figures/batch_remap.py", "figures/figure_embed_lint.py",
    "figures/figure_qc_gate.py", "figures/pregate.py", "figures/qc_metrics.py",
    "figures/visual_check.py", "figures/visual_check_batch.py",
    "citations/textbook_chapter_index.py", "citations/textbook_ref_lint.py", "shared/config.py",
]

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def child_env(**kv):
    e = {k: v for k, v in os.environ.items()
         if k not in ("PYTHONUTF8", "PYTHONIOENCODING", "BOOKS_DIR", "OUTPUT_DIR", "CORPUS_DIR",
                      "T2N_CONFIG_DIR", "T2N_PDF_ROOTS", "INDEXER_SCRIPT", "VAULT_SEARCH_DIR")}
    e["T2N_UPDATE_CHECK"] = "0"
    e.update(kv)
    return e


# --- 1. Python-version guard --------------------------------------------------------------
for rel in CLIS:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    body = list(tree.body)
    while body and (
            (isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
             and isinstance(body[0].value.value, str))
            or (isinstance(body[0], ast.ImportFrom) and body[0].module == "__future__")):
        body.pop(0)
    ok = (len(body) >= 2 and ast.unparse(body[0]) == "import sys"
          and isinstance(body[1], ast.If)
          and ast.unparse(body[1].test) == "sys.version_info < (3, 10)"
          and "sys.exit(2)" in ast.unparse(body[1]))
    check(f"version guard is the first statement: {rel}", ok,
          ast.unparse(body[0])[:80] if body else "")

old_py = os.environ.get("T2N_TEST_OLD_PYTHON")
if old_py:
    ver = subprocess.run([old_py, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"],
                         capture_output=True, text=True).stdout.strip()
    for rel in CLIS:
        r = subprocess.run([old_py, str(ROOT / rel), "--help"], capture_output=True, text=True,
                           env=child_env())
        check(f"Python {ver}: {rel} exits 2 with one readable line",
              r.returncode == 2 and r.stderr.strip() == GUARD_LINE.format(ver) and r.stdout == "",
              (r.returncode, r.stderr[-200:]))
else:
    print("  (T2N_TEST_OLD_PYTHON unset: the run-under-3.9 checks are skipped)")

# --- 1b. missing core packages: one line, not a traceback --------------------------------
# children run without PYTHONUTF8 (child_env), so on a cp1252 Windows their --help text comes
# back in the locale code page: decode with errors="replace" (the lines checked are ASCII)
DEP_LINE = ("textbook-to-note: missing package(s): pymupdf, pdfplumber, Pillow, numpy - run: "
            "pip install -r requirements.txt (inside the tool's venv; AGENTS.md Step 2)")
req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
# lines with a ";" marker are per-platform version caps, not part of the core set
pip_names = re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_.-]*)\s*[<>=][^;#\n]*(?:#.*)?$", req)
for rel in CLIS:
    text = (ROOT / rel).read_text(encoding="utf-8")
    m = re.search(r"_missing = \[_p for _m, _p in \((.*?)\) if", text, re.S)
    named = re.findall(r'\("[^"]+", "([^"]+)"\)', m.group(1)) if m else []
    check(f"package check names exactly requirements.txt's core set: {rel}",
          sorted(named) == sorted(pip_names), (named, pip_names))
    # -S: no site-packages, so none of the four is importable; -I keeps PYTHONPATH etc. out
    r = subprocess.run([sys.executable, "-S", "-I", str(ROOT / rel), "--help"],
                       capture_output=True, text=True, errors="replace", env=child_env())
    check(f"no packages: {rel} exits 2 with one readable line, no traceback",
          r.returncode == 2 and r.stderr.strip() == DEP_LINE and r.stdout == ""
          and "Traceback" not in r.stderr, (r.returncode, r.stderr[-300:]))
    check(f"the missing-package line is ASCII: {rel}", DEP_LINE.isascii())
r = subprocess.run([sys.executable, str(ROOT / "converter" / "convert.py"), "--help"],
                   capture_output=True, text=True, errors="replace", env=child_env())
check("packages present: convert.py --help runs and prints no package line",
      r.returncode == 0 and "missing package" not in r.stderr and r.stdout.startswith("usage:"),
      (r.returncode, r.stderr[-200:]))
for rel in CLIS:  # a misspelt module name in one CLI's check would block that CLI for everyone
    r = subprocess.run([sys.executable, str(ROOT / rel), "--help"], capture_output=True,
                       text=True, errors="replace", env=child_env())
    check(f"packages present: {rel} prints no package line", "missing package" not in r.stderr,
          (r.returncode, r.stderr[-200:]))
probe = ("import sys; sys.modules['requests'] = None; sys.path.insert(0, %r); "
         "import scan_fix_negatives as s; s.verify_dark_with_ollama_vision(['x.png'])"
         % str(ROOT / "converter"))
r = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, errors="replace", env=child_env())
check("--verify-dark without requests: one line, exit 2",
      r.returncode == 2 and r.stderr.strip() == "textbook-to-note: --verify-dark needs the optional "
      "package requests - run: pip install requests" and "Traceback" not in r.stderr,
      (r.returncode, r.stderr[-300:]))


# --- 3. --batch-dir file discovery -------------------------------------------------------
tmp = Path(tempfile.mkdtemp(prefix="t2n_hard_"))
try:
    lib = tmp / "lib"
    (lib / "sub").mkdir(parents=True)
    (lib / "folder.pdf").mkdir()          # a folder that merely looks like a PDF
    for name in ("a.pdf", "B.PDF", "sub/c.Pdf", "d.epub", "E.EPUB", "._a.pdf", "sub/._x.PDF",
                 "notes.txt"):
        (lib / name).write_bytes(b"x")
    got = [p.relative_to(lib).as_posix() for p in cv.batch_sources(lib)]
    check("batch_sources: .pdf/.PDF/.Pdf and .epub/.EPUB found, PDFs before EPUBs",
          sorted(got[:3], key=str.lower) == ["a.pdf", "B.PDF", "sub/c.Pdf"]
          and sorted(got[3:], key=str.lower) == ["d.epub", "E.EPUB"], got)
    check("batch_sources: AppleDouble ._* files and folders are skipped",
          not any(Path(g).name.startswith("._") for g in got) and "folder.pdf" not in got, got)

    # end to end: the sample as an upper-case .PDF is converted by --batch-dir
    books, out, cfg, corpus = tmp / "books", tmp / "output", tmp / "cfg", tmp / "corpus"
    books.mkdir()
    cfg.mkdir()
    shutil.copy2(SAMPLE, books / (SAMPLE.stem + ".PDF"))
    (books / ("._" + SAMPLE.name)).write_bytes(b"\x00\x05\x16\x07AppleDouble")
    corpus.mkdir()  # the sample's outline needs its split config, as in the quickstart
    shutil.copy2(SAMPLE.parent / "_split_config.json", corpus / "_split_config.json")
    env = child_env(BOOKS_DIR=str(books), OUTPUT_DIR=str(out), T2N_CONFIG_DIR=str(cfg),
                    CORPUS_DIR=str(corpus), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", str(HERE / "convert.py"), "--batch-dir", str(books)],
                       capture_output=True, env=env, timeout=600)
    so = r.stdout.decode("utf-8", "replace")
    check("--batch-dir: the sample as .PDF converted, its ._ AppleDouble twin ignored",
          r.returncode == 0 and "Found 1 PDFs" in so and (out / SAMPLE.stem / "full_text.md").exists(),
          (r.returncode, so[-300:], r.stderr[-300:]))

    # --- 2. non-UTF-8 stdout ------------------------------------------------------------
    cp = dict(env, PYTHONUTF8="0", PYTHONIOENCODING="cp1252")
    runs = []
    for i in range(2):  # the second run has nothing to resplit and prints "✓ nothing to resplit"
        runs.append(subprocess.run(
            [sys.executable, "-B", str(HERE / "post_convert.py"), "--resplit-only",
             "--corpus", str(corpus)], capture_output=True, env=cp, timeout=600))
    r = runs[1]
    check("cp1252 stdout: post_convert --resplit-only (second run) exits 0, no traceback",
          runs[0].returncode == 0 and r.returncode == 0 and b"Traceback" not in r.stderr,
          (runs[0].returncode, r.returncode, r.stderr[-300:]))
    check("cp1252 stdout: the unencodable marker becomes '?'",
          b"? nothing to resplit" in r.stdout, r.stdout[-300:])
    r = subprocess.run([sys.executable, "-B", str(HERE / "post_convert.py"), "--resplit-only",
                        "--corpus", str(corpus)], capture_output=True,
                       env=dict(env, PYTHONIOENCODING="utf-8"), timeout=600)
    check("UTF-8 stdout: the marker is printed unchanged",
          r.returncode == 0 and "✓ nothing to resplit".encode("utf-8") in r.stdout, r.stdout[-300:])
    r = subprocess.run([sys.executable, "-B", str(HERE / "post_convert.py"), "--verify"],
                       capture_output=True, env=cp, timeout=600)
    check("cp1252 stdout: post_convert --verify exits 0",
          r.returncode == 0 and b"Traceback" not in r.stderr, (r.returncode, r.stderr[-300:]))

    notes = tmp / "notes"
    notes.mkdir()
    (notes / "a.png").write_bytes(b"png")
    (notes / "note.md").write_text("![[missing.png]]\n", encoding="utf-8")
    lint = [sys.executable, "-B", str(ROOT / "figures" / "figure_embed_lint.py"), str(notes),
            "--notes-dir", str(notes)]
    r = subprocess.run(lint, capture_output=True, env=cp, timeout=120)
    check("cp1252 stdout: figure_embed_lint reports (exit 1), does not crash",
          r.returncode == 1 and b"Traceback" not in r.stderr and b"? 1 note(s)" in r.stdout,
          (r.returncode, r.stdout[-200:], r.stderr[-300:]))
    r = subprocess.run(lint, capture_output=True, env=dict(env, PYTHONIOENCODING="utf-8"), timeout=120)
    check("UTF-8 stdout: figure_embed_lint prints its marker unchanged",
          r.returncode == 1 and "❌ 1 note(s)".encode("utf-8") in r.stdout, r.stdout[-200:])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# --- 4. junctions on Python 3.10/3.11 ------------------------------------------------------
tmp = Path(tempfile.mkdtemp(prefix="t2n_junc_"))
try:
    target, link = tmp / "target", tmp / "link"
    target.mkdir()
    check("lstat fallback: a plain folder is not a junction", not rs._lstat_is_junction(target))
    check("lstat fallback: a missing path is not a junction (no exception)",
          not rs._lstat_is_junction(tmp / "nope"))
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        check("lstat fallback: a junction is a junction (what 3.10/3.11 use)",
              rs._lstat_is_junction(link))
        check("is_junction / _is_dir_link agree on the junction",
              rs.is_junction(link) and rs._is_dir_link(link))
    else:
        os.symlink(target, link, target_is_directory=True)
        check("lstat fallback: a symlink is not a junction", not rs._lstat_is_junction(link))
        check("_is_dir_link: a symlink is a link", rs._is_dir_link(link))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# --- 5. figure-reference markers -----------------------------------------------------------
def refs(text):
    out, _ = cv.annotate_fig_refs(text, 5)
    return out


s = refs("as in Figure 1.4 and Figure 1.5 below")
check("'Figure 1.4 and Figure 1.5': two whole references, no split word",
      "F <!--" not in s and "-->igure" not in s
      and "Figure 1.4 <!-- REF: Figure 1.4 → see PDF page 5 -->" in s
      and "Figure 1.5 <!-- REF: Figure 1.5 → see PDF page 5 -->" in s, s)
s = refs("Figure 1.4, which shows the cell")
check("'Figure 1.4, which': the reference stops at 1.4",
      "<!-- REF: Figure 1.4 → see PDF page 5 --> , which" in s or
      "Figure 1.4 <!-- REF: Figure 1.4 → see PDF page 5 -->, which" in s, s)
s = refs("from Figure 1.4 to Figure 1.6.")
check("'Figure 1.4 to Figure 1.6': two whole references",
      "<!-- REF: Figure 1.4 → " in s and "<!-- REF: Figure 1.6 → " in s and "-->igure" not in s, s)
s = refs("Figure 2.3a and b show the joint")
check("'Figure 2.3a and b': panel letters kept in one reference",
      "<!-- REF: Figure 2.3a and b → see PDF page 5 -->" in s, s)
s = refs("(Fig. 5.1A to C).")
check("'Fig. 5.1A to C': panel range kept in one reference",
      "<!-- REF: Fig. 5.1A to C → see PDF page 5 -->" in s, s)

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {detail!r}"[:400]))
print(f"\n{len(results) - len(fails)}/{len(results)} pass")
sys.exit(1 if fails else 0)
